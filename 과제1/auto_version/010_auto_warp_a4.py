"""Automatically detect an A4 paper and warp it to a front-facing view.

Lecture reference:
- 011_image_processing/030_filtering: Gaussian blur
- 011_image_processing/060_edges: Canny edge detection
- 011_image_processing/070_contours: contour detection and contour approximation
- 010_opencv_basics/021_image_editing/020_image_transformation.py:
  perspective transform with getPerspectiveTransform and warpPerspective
"""
import argparse
import os

import cv2
import numpy as np


A4_RATIO = 297 / 210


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


def order_points(points):
    # Perspective transform needs corners in this order:
    # top-left, top-right, bottom-right, bottom-left.
    points = np.asarray(points, dtype=np.float32)
    sums = points.sum(axis=1)
    diffs = np.diff(points, axis=1).reshape(-1)

    ordered = np.zeros((4, 2), dtype=np.float32)
    ordered[0] = points[np.argmin(sums)]   # top-left
    ordered[2] = points[np.argmax(sums)]   # bottom-right
    ordered[1] = points[np.argmin(diffs)]  # top-right
    ordered[3] = points[np.argmax(diffs)]  # bottom-left
    return ordered


def resize_for_detection(image, max_side=1200):
    # Large phone images are resized only for faster edge/contour detection.
    # The final corner coordinates are scaled back to the original image size.
    height, width = image.shape[:2]
    scale = max_side / max(height, width)

    if scale >= 1:
        return image.copy(), 1.0

    resized = cv2.resize(image, None, fx=scale, fy=scale,
                         interpolation=cv2.INTER_AREA)
    return resized, scale


def find_paper_corners(image):
    resized, scale = resize_for_detection(image=image)

    # Lecture: 010_opencv_basics/021_image_editing/010_color_conversion.py
    # Convert BGR image to grayscale before filtering and edge detection.
    gray = cv2.cvtColor(src=resized, code=cv2.COLOR_BGR2GRAY)

    # Lecture: 011_image_processing/030_filtering/020_gaussian_blur.py
    # Blur reduces small texture/noise before Canny edge detection.
    blurred = cv2.GaussianBlur(src=gray, ksize=(5, 5), sigmaX=0)

    # Lecture: 011_image_processing/060_edges/020_canny.py
    # Canny extracts strong boundaries such as the A4 paper outline.
    edges = cv2.Canny(image=blurred, threshold1=40, threshold2=140)

    # Lecture: 011_image_processing/050_morphology
    # Dilation/erosion connects broken edge segments around the paper border.
    kernel = np.ones((5, 5), dtype=np.uint8)
    edges = cv2.dilate(src=edges, kernel=kernel, iterations=1)
    edges = cv2.erode(src=edges, kernel=kernel, iterations=1)

    # Lecture: 011_image_processing/070_contours/010_find_contours.py
    # Find external contours and choose a large quadrilateral as the A4 paper.
    contours, _ = cv2.findContours(image=edges, mode=cv2.RETR_EXTERNAL,
                                   method=cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)

    for contour in contours[:10]:
        peri = cv2.arcLength(curve=contour, closed=True)

        # Lecture: 011_image_processing/070_contours/040_contour_approximation.py
        # approxPolyDP simplifies the contour; a paper should become 4 points.
        approx = cv2.approxPolyDP(curve=contour, epsilon=0.02 * peri,
                                  closed=True)

        if len(approx) == 4 and cv2.contourArea(approx) > 10000:
            corners = approx.reshape(4, 2).astype(np.float32) / scale
            return order_points(corners), edges

    raise RuntimeError("Could not detect four A4 corners automatically.")


def warp_a4(image, corners, output_width=900):
    # A4 paper ratio is 210 x 297, so the output keeps that portrait ratio.
    output_height = int(output_width * A4_RATIO)
    dst = np.array([
        [0, 0],
        [output_width - 1, 0],
        [output_width - 1, output_height - 1],
        [0, output_height - 1],
    ], dtype=np.float32)

    # Lecture: 010_opencv_basics/021_image_editing/020_image_transformation.py
    # Map the detected quadrilateral to a straight rectangular A4 image.
    matrix = cv2.getPerspectiveTransform(src=corners, dst=dst)
    warped = cv2.warpPerspective(src=image, M=matrix,
                                 dsize=(output_width, output_height))
    return warped


def draw_corners(image, corners):
    # Lecture: 010_opencv_basics/021_image_editing/011_draw_shapes.py
    # Draw the detected quadrilateral and corner numbers for visual checking.
    preview = image.copy()
    points = corners.astype(np.int32)

    cv2.polylines(img=preview, pts=[points], isClosed=True,
                  color=(0, 0, 255), thickness=4, lineType=cv2.LINE_AA)

    for idx, (x, y) in enumerate(points, start=1):
        cv2.circle(img=preview, center=(int(x), int(y)), radius=12,
                   color=(255, 0, 0), thickness=-1, lineType=cv2.LINE_AA)
        cv2.putText(img=preview, text=str(idx), org=(int(x) + 12, int(y) - 12),
                    fontFace=cv2.FONT_HERSHEY_SIMPLEX, fontScale=1.0,
                    color=(255, 0, 0), thickness=2, lineType=cv2.LINE_AA)
    return preview


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default=os.path.join("과제1", "input",
                             "a4_perspective.jpg"),
        help="Path to the angled A4 image.",
    )
    parser.add_argument(
        "--output-dir",
        default=os.path.join("과제1", "auto_version",
                             "output"),
        help="Directory where output images are saved.",
    )
    parser.add_argument("--width", type=int, default=900,
                        help="Output document width in pixels.")
    return parser.parse_args()


def main():
    args = parse_args()
    image = read_image(path=args.input)

    os.makedirs(args.output_dir, exist_ok=True)

    corners, edges = find_paper_corners(image=image)
    warped = warp_a4(image=image, corners=corners, output_width=args.width)
    preview = draw_corners(image=image, corners=corners)

    write_image(path=os.path.join(args.output_dir, "01_edges.png"),
                image=edges)
    write_image(path=os.path.join(args.output_dir, "02_detected_corners.png"),
                image=preview)
    write_image(path=os.path.join(args.output_dir, "03_warped_a4.png"),
                image=warped)

    print("Detected corners:")
    for name, point in zip(["top-left", "top-right", "bottom-right",
                            "bottom-left"], corners):
        print(f"{name}: ({point[0]:.1f}, {point[1]:.1f})")
    print("Saved results to:", args.output_dir)


if __name__ == "__main__":
    main()
