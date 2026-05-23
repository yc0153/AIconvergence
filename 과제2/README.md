# A4 Document Noise Assignment

두 번째 과제인 A4 문서 노이즈 추가 및 제거 코드입니다. 과제 1의 자동 보정 결과를 입력으로 사용합니다.

## 폴더 구조

| 경로 | 설명 |
| --- | --- |
| `auto_version/010_auto_shadow_remove.py` | A4 이미지에 여러 문서 노이즈를 합성하고 자동으로 제거합니다. |
| `auto_version/output/` | 원본, 노이즈 추가 이미지, 노이즈 마스크, 제거 결과가 저장됩니다. |

## 실행

먼저 과제 1 자동 버전 결과가 있어야 합니다.

```text
과제1/auto_version/output/03_warped_a4.png
```

그 다음 아래 명령을 실행합니다.

```bash
python 과제2/auto_version/010_auto_shadow_remove.py
```

Windows Python에 OpenCV가 설치된 환경에서는 다음처럼 실행할 수도 있습니다.

```bash
python.exe 과제2/auto_version/010_auto_shadow_remove.py
```

## 추가한 노이즈

| 노이즈 | 설명 | 제거 방법 |
| --- | --- | --- |
| 그림자 | 대각선 방향의 어두운 조명 변화 | 큰 Gaussian blur로 배경 조명 추정 후 `cv2.divide` |
| Gaussian noise | 전체 이미지에 퍼지는 작은 밝기 흔들림 | `GaussianBlur` |
| Salt-and-pepper | 흰 점/검은 점 형태의 픽셀 노이즈 | `medianBlur` |
| 먼지/얼룩 | 작은 어두운 원형 얼룩 | `medianBlur`, `morphologyEx` |
| JPEG 압축 노이즈 | 낮은 품질 JPEG 저장에서 생기는 블록/손실 느낌 | `GaussianBlur` |

## 저장 결과

| 파일 | 설명 |
| --- | --- |
| `01_original_a4.png` | 과제 1에서 정면화한 A4 입력 이미지입니다. |
| `02_all_noise_added.png` | 그림자, Gaussian, salt-and-pepper, 먼지/얼룩, JPEG 압축 노이즈를 추가한 이미지입니다. |
| `03_shadow_mask.png` | 합성에 사용한 그림자 마스크입니다. 어두운 영역일수록 그림자가 강합니다. |
| `04_dust_mask.png` | 합성에 사용한 먼지/얼룩 마스크입니다. |
| `05_estimated_background.png` | 큰 Gaussian blur로 추정한 배경 조명 성분입니다. |
| `06_noise_removed_result.png` | 여러 노이즈를 줄인 최종 결과 이미지입니다. |
| `07_binary_document.png` | adaptive threshold와 morphology로 이진화한 참고 결과입니다. |

## 처리 흐름

```text
정면 A4 이미지
-> 그림자, Gaussian, salt-and-pepper, 먼지/얼룩, JPEG 압축 노이즈 합성
-> median blur로 salt-and-pepper 완화
-> Gaussian blur로 작은 입자 노이즈 완화
-> grayscale 변환
-> 큰 Gaussian blur로 배경 조명 추정
-> cv2.divide로 조명/그림자 보정
-> morphology opening
-> adaptive threshold + morphology 참고 결과 생성
```

## 사용한 수업 내용

- `cv2.cvtColor`: grayscale 변환
- `cv2.GaussianBlur`: 그림자처럼 천천히 변하는 배경 조명 추정
- `cv2.medianBlur`: salt-and-pepper 노이즈 완화
- `cv2.divide`: 원본 밝기를 배경 조명으로 보정
- `cv2.adaptiveThreshold`: 위치별 밝기 차이를 고려한 이진화
- `cv2.morphologyEx`: 작은 노이즈 제거와 글자/선 정리
