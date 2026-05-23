"""Manually select A4 paper corners and warp it to a front-facing view.

Lecture reference:
- 010_opencv_basics/030_mouse_and_trackbars: mouse callback usage
- 010_opencv_basics/021_image_editing/011_draw_shapes.py: drawing points/lines/text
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


def parse_points(text):
    # Allows non-GUI execution by passing the four A4 corners from the command line.
    values = [float(value.strip()) for value in text.split(",")]

    if len(values) != 8:
        raise ValueError("Use eight comma-separated values: x1,y1,x2,y2,x3,y3,x4,y4")

    points = np.array(values, dtype=np.float32).reshape(4, 2)
    return order_points(points)


def collect_points_with_mouse(image):
    # Lecture: 010_opencv_basics/030_mouse_and_trackbars/010_mouse_drawing_and_contrast.py
    # setMouseCallback collects four manually clicked paper corners.
    points = []
    preview = image.copy()
    max_side = 1100
    height, width = image.shape[:2]
    scale = min(1.0, max_side / max(height, width))
    shown = cv2.resize(image, None, fx=scale, fy=scale,
                       interpolation=cv2.INTER_AREA)
    preview = shown.copy()

    def on_mouse(event, x, y, flags, param):
        nonlocal preview

        if event != cv2.EVENT_LBUTTONDOWN or len(points) >= 4:
            return

        original_point = [x / scale, y / scale]
        points.append(original_point)

        # Lecture: 010_opencv_basics/021_image_editing/011_draw_shapes.py
        # Mark clicked points directly on the preview.
        cv2.circle(img=preview, center=(x, y), radius=8,
                   color=(0, 0, 255), thickness=-1, lineType=cv2.LINE_AA)
        cv2.putText(img=preview, text=str(len(points)), org=(x + 10, y - 10),
                    fontFace=cv2.FONT_HERSHEY_SIMPLEX, fontScale=0.8,
                    color=(0, 0, 255), thickness=2, lineType=cv2.LINE_AA)
        cv2.imshow("click 4 A4 corners", preview)

    cv2.namedWindow("click 4 A4 corners", cv2.WINDOW_NORMAL)
    cv2.setMouseCallback("click 4 A4 corners", on_mouse)

    while True:
        cv2.imshow("click 4 A4 corners", preview)
        key = cv2.waitKey(20) & 0xFF

        if key == ord("r"):
            points.clear()
            preview = shown.copy()
        elif key in [13, ord("q"), 27] or len(points) == 4:
            break

    cv2.destroyAllWindows()

    if len(points) != 4:
        raise RuntimeError("Four corner points were not selected.")

    return order_points(np.array(points, dtype=np.float32))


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
    # Map the selected quadrilateral to a straight rectangular A4 image.
    matrix = cv2.getPerspectiveTransform(src=corners, dst=dst)
    warped = cv2.warpPerspective(src=image, M=matrix,
                                 dsize=(output_width, output_height))
    return warped


def draw_corners(image, corners):
    # Lecture: 010_opencv_basics/021_image_editing/011_draw_shapes.py
    # Draw the selected quadrilateral and corner numbers for visual checking.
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
        default=os.path.join("과제1", "manual_version",
                             "output"),
        help="Directory where output images are saved.",
    )
    parser.add_argument(
        "--points",
        default=None,
        help="Optional corner points: x1,y1,x2,y2,x3,y3,x4,y4. Any order is allowed.",
    )
    parser.add_argument("--width", type=int, default=900,
                        help="Output document width in pixels.")
    return parser.parse_args()


def main():
    args = parse_args()
    image = read_image(path=args.input)

    os.makedirs(args.output_dir, exist_ok=True)

    if args.points:
        corners = parse_points(text=args.points)
    else:
        corners = collect_points_with_mouse(image=image)

    warped = warp_a4(image=image, corners=corners, output_width=args.width)
    preview = draw_corners(image=image, corners=corners)

    write_image(path=os.path.join(args.output_dir, "01_manual_corners.png"),
                image=preview)
    write_image(path=os.path.join(args.output_dir, "02_warped_a4.png"),
                image=warped)

    print("Selected corners:")
    for name, point in zip(["top-left", "top-right", "bottom-right",
                            "bottom-left"], corners):
        print(f"{name}: ({point[0]:.1f}, {point[1]:.1f})")
    print("Saved results to:", args.output_dir)


if __name__ == "__main__":
    main()
