# A4 Perspective Transform Assignment

비스듬히 촬영한 A4 용지를 정면에서 찍은 것처럼 펴는 과제 폴더입니다. 자동 검출 버전과 수동 좌표 지정 버전을 따로 두었습니다.

## 폴더 구조

| 경로 | 설명 |
| --- | --- |
| `input/` | 원본 A4 사진을 넣는 폴더입니다. 기본 파일명은 `a4_perspective.jpg`입니다. |
| `auto_version/010_auto_warp_a4.py` | Canny edge와 contour를 이용해 A4 외곽을 자동 검출하고 perspective transform을 적용합니다. |
| `auto_version/output/` | 자동 검출 버전의 edge, 검출 꼭짓점, 정면화 결과가 저장됩니다. |
| `manual_version/010_manual_warp_a4.py` | 마우스로 네 꼭짓점을 직접 찍거나 좌표를 인자로 넣어 perspective transform을 적용합니다. |
| `manual_version/output/` | 수동 버전의 선택 꼭짓점, 정면화 결과가 저장됩니다. |

## 준비

촬영한 이미지를 아래 경로에 저장합니다.

```text
과제1/input/a4_perspective.jpg
```

종이와 배경의 색 차이가 크고, A4 네 모서리가 보이는 사진일수록 자동 검출이 잘 됩니다.

## 자동 검출 버전

```bash
python 과제1/auto_version/010_auto_warp_a4.py
```

저장 결과:

| 파일 | 설명 |
| --- | --- |
| `auto_version/output/01_edges.png` | Canny edge 결과입니다. |
| `auto_version/output/02_detected_corners.png` | 자동으로 찾은 A4 외곽선과 꼭짓점입니다. |
| `auto_version/output/03_warped_a4.png` | 정면 A4 비율로 편 결과입니다. |

## 수동 좌표 버전

마우스로 네 꼭짓점을 클릭하는 방식입니다.

```bash
python 과제1/manual_version/010_manual_warp_a4.py
```

사용법:

- A4의 네 모서리를 순서 상관없이 클릭합니다.
- `r`: 클릭한 점 초기화
- `Enter`, `q`, `Esc`: 종료

좌표를 직접 넣을 수도 있습니다.

```bash
python 과제1/manual_version/010_manual_warp_a4.py --points "420,50,1220,350,1280,1700,260,1860"
```

좌표는 `x1,y1,x2,y2,x3,y3,x4,y4` 형식이며, 순서는 상관없습니다. 코드는 자동으로 top-left, top-right, bottom-right, bottom-left 순서로 정렬합니다.

저장 결과:

| 파일 | 설명 |
| --- | --- |
| `manual_version/output/01_manual_corners.png` | 직접 선택한 A4 꼭짓점입니다. |
| `manual_version/output/02_warped_a4.png` | 정면 A4 비율로 편 결과입니다. |

## 현재 A4.jpg 실행 결과

루트에 있던 `A4.jpg`를 `input/a4_perspective.jpg`로 복사해서 실행했습니다. 자동 검출된 꼭짓점은 다음과 같습니다.

| 위치 | 좌표 |
| --- | --- |
| top-left | `(930.7, 104.2)` |
| top-right | `(2694.7, 806.4)` |
| bottom-right | `(2856.0, 3578.4)` |
| bottom-left | `(584.6, 3800.2)` |

같은 결과를 수동 좌표 버전으로 재현하려면 아래처럼 실행하면 됩니다.

```bash
python 과제1/manual_version/010_manual_warp_a4.py --points "930.7,104.2,2694.7,806.4,2856.0,3578.4,584.6,3800.2"
```

## 사용한 수업 내용

- `cv2.cvtColor`: grayscale 변환
- `cv2.GaussianBlur`: 노이즈 완화
- `cv2.Canny`: 에지 검출
- `cv2.findContours`: 외곽선 찾기
- `cv2.approxPolyDP`: 사각형 꼭짓점 근사
- `cv2.getPerspectiveTransform`: 원근 변환 행렬 계산
- `cv2.warpPerspective`: A4를 정면 이미지로 변환
