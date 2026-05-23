"""Add synthetic document noise to an A4 image and remove it automatically.

Lecture reference:
- 011_image_processing/030_filtering: Gaussian blur and median blur
- 011_image_processing/020_contrast: brightness/contrast correction idea
- 011_image_processing/040_thresholding: adaptive threshold
- 011_image_processing/050_morphology: opening/closing cleanup
"""
import argparse
import os

import cv2
import numpy as np


RNG = np.random.default_rng(seed=16)


def read_image(path):
    # Korean folder names can fail with cv2.imread on Windows, so decode manually.
    data = np.fromfile(file=path, dtype=np.uint8)
    image = cv2.imdecode(buf=data, flags=cv2.IMREAD_COLOR)

    if image is None:
        raise FileNotFoundError(f"Input image not found: {path}")

    return image


def write_image(path, image):
    # Same reason as read_image: this keeps output working in Korean paths.
    ext = os.path.splitext(path)[1]
    ok, encoded = cv2.imencode(ext=ext, img=image)

    if not ok:
        raise RuntimeError(f"Failed to encode image: {path}")

    encoded.tofile(path)


def add_shadow_noise(image):
    # Creates a smooth artificial shadow. This is synthetic data generation;
    # removal later uses lecture filtering/contrast concepts.
    height, width = image.shape[:2]
    y_grid, x_grid = np.mgrid[0:height, 0:width].astype(np.float32)

    diagonal = (0.65 * x_grid + 1.0 * y_grid) / (0.65 * width + height)
    diagonal_shadow = 1.0 - 0.38 * diagonal

    center_x = width * 0.72
    center_y = height * 0.28
    radius = min(width, height) * 0.55
    distance = np.sqrt((x_grid - center_x) ** 2 + (y_grid - center_y) ** 2)
    soft_spot = np.clip(distance / radius, 0, 1)
    local_shadow = 0.70 + 0.30 * soft_spot

    shadow_mask = np.minimum(diagonal_shadow, local_shadow)
    # Lecture: 011_image_processing/030_filtering/020_gaussian_blur.py
    # Blur makes the shadow gradual rather than a hard edge.
    shadow_mask = cv2.GaussianBlur(src=shadow_mask, ksize=(0, 0),
                                   sigmaX=45, sigmaY=45)
    shadow_mask = np.clip(shadow_mask, 0.45, 1.0)

    noisy = image.astype(np.float32) * shadow_mask[:, :, None]
    return np.clip(noisy, 0, 255).astype(np.uint8), shadow_mask


def add_gaussian_noise(image, sigma=6):
    # Adds fine sensor-like noise so Gaussian blur can be tested.
    noise = RNG.normal(loc=0, scale=sigma, size=image.shape)
    noisy = image.astype(np.float32) + noise
    return np.clip(noisy, 0, 255).astype(np.uint8)


def add_salt_and_pepper_noise(image, amount=0.003):
    # Adds black/white dot noise, which median blur handles well.
    noisy = image.copy()
    height, width = image.shape[:2]
    random_map = RNG.random(size=(height, width))

    salt = random_map < (amount / 2)
    pepper = (random_map >= (amount / 2)) & (random_map < amount)

    noisy[salt] = 255
    noisy[pepper] = 0
    return noisy


def add_dust_stains(image, count=22):
    # Adds small dark stains similar to dust or scanner marks.
    noisy = image.copy().astype(np.float32)
    height, width = image.shape[:2]
    dust_mask = np.zeros((height, width), dtype=np.float32)

    for _ in range(count):
        center = (int(RNG.integers(0, width)), int(RNG.integers(0, height)))
        radius = int(RNG.integers(1, 5))
        intensity = float(RNG.uniform(8, 18))
        cv2.circle(img=dust_mask, center=center, radius=radius,
                   color=intensity, thickness=-1, lineType=cv2.LINE_AA)

    # Lecture: 011_image_processing/030_filtering/020_gaussian_blur.py
    # Slight blur makes dust spots look less artificial.
    dust_mask = cv2.GaussianBlur(src=dust_mask, ksize=(0, 0),
                                 sigmaX=1.0, sigmaY=1.0)
    noisy -= dust_mask[:, :, None]
    return np.clip(noisy, 0, 255).astype(np.uint8), dust_mask


def add_jpeg_artifacts(image, quality=45):
    # Simulates compression artifacts by encoding/decoding with low JPEG quality.
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    ok, encoded = cv2.imencode(ext=".jpg", img=image, params=encode_params)

    if not ok:
        raise RuntimeError("Failed to add JPEG artifacts.")

    return cv2.imdecode(buf=encoded, flags=cv2.IMREAD_COLOR)


def add_all_noises(image):
    # Apply all noise types so the output image visibly differs from the original.
    shadowed, shadow_mask = add_shadow_noise(image=image)
    noisy = add_gaussian_noise(image=shadowed)
    noisy = add_salt_and_pepper_noise(image=noisy)
    noisy, dust_mask = add_dust_stains(image=noisy)
    noisy = add_jpeg_artifacts(image=noisy)
    return noisy, shadow_mask, dust_mask


def remove_shadow_by_illumination(gray):
    # A large blur estimates slow illumination changes such as shadows.
    # Lecture: 011_image_processing/030_filtering/020_gaussian_blur.py
    background = cv2.GaussianBlur(src=gray, ksize=(0, 0),
                                  sigmaX=55, sigmaY=55)

    # Lecture: 011_image_processing/020_contrast/010_adjust_contrast.py
    # This is brightness normalization: divide by estimated background lighting.
    corrected = cv2.divide(src1=gray, src2=background, scale=255)
    corrected = cv2.normalize(src=corrected, dst=None, alpha=0, beta=255,
                              norm_type=cv2.NORM_MINMAX)
    return corrected.astype(np.uint8), background


def remove_mixed_noise(image):
    # Lecture: 011_image_processing/030_filtering/030_median_blur.py
    # Median blur removes salt-and-pepper dots while preserving edges better
    # than a simple average filter.
    denoised = cv2.medianBlur(src=image, ksize=3)

    # Lecture: 011_image_processing/030_filtering/020_gaussian_blur.py
    # A small Gaussian blur reduces remaining fine grain.
    denoised = cv2.GaussianBlur(src=denoised, ksize=(3, 3), sigmaX=0)

    # Lecture: 010_opencv_basics/021_image_editing/010_color_conversion.py
    # Convert to grayscale before lighting correction and thresholding.
    gray = cv2.cvtColor(src=denoised, code=cv2.COLOR_BGR2GRAY)
    corrected, background = remove_shadow_by_illumination(gray=gray)
    return corrected, background


def clean_document(corrected):
    # Lecture: 011_image_processing/040_thresholding/040_adaptive_threshold.py
    # Adaptive threshold separates dark text/lines from a non-uniform background.
    binary = cv2.adaptiveThreshold(
        src=corrected,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=31,
        C=12,
    )

    # Lecture: 011_image_processing/050_morphology
    # Opening removes isolated dots; closing reconnects small gaps in text/lines.
    kernel = np.ones((2, 2), dtype=np.uint8)
    cleaned = cv2.morphologyEx(src=binary, op=cv2.MORPH_OPEN,
                               kernel=kernel, iterations=1)
    cleaned = cv2.morphologyEx(src=cleaned, op=cv2.MORPH_CLOSE,
                               kernel=kernel, iterations=1)
    return cleaned


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default=os.path.join("과제1", "auto_version",
                             "output", "03_warped_a4.png"),
        help="Front-facing A4 image. Default uses assignment 1 auto output.",
    )
    parser.add_argument(
        "--output-dir",
        default=os.path.join("과제2", "auto_version",
                             "output"),
        help="Directory where output images are saved.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    image = read_image(path=args.input)

    os.makedirs(args.output_dir, exist_ok=True)

    noisy, shadow_mask, dust_mask = add_all_noises(image=image)
    corrected, background = remove_mixed_noise(image=noisy)
    cleaned = clean_document(corrected=corrected)

    write_image(path=os.path.join(args.output_dir, "01_original_a4.png"),
                image=image)
    write_image(path=os.path.join(args.output_dir, "02_all_noise_added.png"),
                image=noisy)
    write_image(path=os.path.join(args.output_dir, "03_shadow_mask.png"),
                image=(shadow_mask * 255).astype(np.uint8))
    write_image(path=os.path.join(args.output_dir, "04_dust_mask.png"),
                image=np.clip(dust_mask, 0, 255).astype(np.uint8))
    write_image(path=os.path.join(args.output_dir, "05_estimated_background.png"),
                image=background)
    write_image(path=os.path.join(args.output_dir, "06_noise_removed_result.png"),
                image=corrected)
    write_image(path=os.path.join(args.output_dir, "07_binary_document.png"),
                image=cleaned)

    print("Saved results to:", args.output_dir)
    print("Input:", args.input)
    print("Main result: 06_noise_removed_result.png")
    print("Binary reference: 07_binary_document.png")


if __name__ == "__main__":
    main()
