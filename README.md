# OrderLab — Python CI/CD 실습

Ruff · pytest · GitHub Actions로 **코드 품질 검사 → 테스트 자동화 → 정적 보고서 배포**까지 구성한 실습 프로젝트.
하나의 주문 계산 프로그램을 5단계(Level 1~5)로 확장하면서, 각 단계마다 테스트와 CI/CD를 함께 추가했다.

- **배포 URL:** https://riceburgerrr.github.io/git-practice/
- **워크플로:** [`.github/workflows/ci-cd.yaml`](.github/workflows/ci-cd.yaml)

## 1. 프로젝트 구조

```
├── .github/workflows/ci-cd.yaml   # CI(lint, test) + CD(build-pages, deploy)
├── orderlab/
│   ├── __init__.py
│   ├── pricing.py        # Level 1-2: 가격 계산, 할인·배송비 규칙
│   ├── csv_report.py     # Level 3: CSV 매출 집계
│   └── api.py            # Level 4: FastAPI 주문 API (create_app 팩토리)
├── tests/
│   ├── conftest.py       # sample_csv fixture
│   ├── test_pricing.py
│   ├── test_csv_report.py
│   └── test_api.py
├── data/sample_orders.csv
├── generate_report.py    # Level 5: site/index.html 생성
├── requirements-dev.txt
└── pyproject.toml        # pytest · Ruff 설정
```

## 2. 로컬 실행 방법

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux
python -m pip install -r requirements-dev.txt

# 정적 검사 (CI와 동일)
ruff check .
ruff format --check .

# 자동 수정은 로컬에서만
ruff check . --fix
ruff format .

# 테스트 + 커버리지
python -m pytest -v
python -m pytest --cov=orderlab --cov-report=term-missing

# 보고서 생성 → site/index.html
python generate_report.py
```

## 3. 단계별 구현 내용

| Level | 기능 | 테스트 기법 | 자동화 |
|---|---|---|---|
| 1 | `subtotal()` 가격 × 수량, 음수 거부 | `assert`, `pytest.raises` | Push/PR 시 Ruff + pytest |
| 2 | `final_total()` 할인 0~100%, 50,000원 미만 배송비 3,000원 | `parametrize`, 경계값 분석 | 실패 시 merge 차단 |
| 3 | `revenue_from_csv()` CSV 매출 집계 | `tmp_path`, `fixture` | coverage.xml artifact 업로드 |
| 4 | FastAPI `POST /orders`, `GET /orders/{id}` | `TestClient`, 201/200/404/422 | lint / test 분리, OS matrix |
| 5 | 정적 매출 보고서 | 회귀 테스트 | CI 통과 후 GitHub Pages 배포 |

### 테스트 설계 (정상 · 경계 · 예외)

| 대상 | 입력 | 기대 결과 | 범주 |
|---|---|---|---|
| `subtotal` | 10,000 × 2 | 20,000 | 정상 |
| `subtotal` | 0 × 3 | 0 | 경계 |
| `subtotal` | -100 × 2 | `ValueError` | 예외 |
| `final_total` | 49,999 × 1, 할인 0% | 52,999 (배송비 부과) | 경계 직전 |
| `final_total` | 50,000 × 1, 할인 0% | 50,000 (무료 배송) | 경계 |
| `final_total` | 50,001 × 1, 할인 0% | 50,001 (무료 배송) | 경계 직후 |
| `final_total` | 100,000 × 1, 할인 50% | 50,000 (할인 후 경계) | 경계 |
| `final_total` | 할인 -1% / 101% | `ValueError` | 예외 |
| `revenue_from_csv` | 빈 CSV / 없는 파일 / 숫자 아닌 값 | 0 / `FileNotFoundError` / `ValueError` | 경계·예외 |
| API | `quantity: 0`, `price: -1` | 422 | 예외 |
| API | 없는 주문 ID | 404 | 예외 |

결과: **테스트 24개 PASS** (기존 `test_calculator.py` 포함), `orderlab` 패키지 **커버리지 100%**.

## 4. CI/CD 파이프라인

```
PR → main         : lint ─┬─▶ (build-pages, deploy 는 skipped)
                    test ─┘    test = ubuntu-latest, windows-latest

push(merge) → main: lint ─┬─▶ build-pages ─▶ deploy (GitHub Pages)
                    test ─┘
```

- **lint:** `ruff check .`, `ruff format --check .` (CI에서는 `--fix` 없이 검사만)
- **test:** OS matrix(Ubuntu/Windows)에서 pytest + 커버리지, `coverage.xml`을 artifact로 업로드(`if: always()`)
- **build-pages:** `if: github.event_name == 'push'` + `needs: [lint, test]` → PR에서는 실행하지 않고, CI 실패 시에도 실행하지 않음
- **deploy:** `needs: build-pages`, 권한은 deploy job에만 `pages: write`, `id-token: write` 부여 (워크플로 기본은 `contents: read`)

## 5. 실패 재현 기록

| 커밋 | 내용 | 결과 |
|---|---|---|
| `a2859c1` | 배송비 조건 `<` → `<=`로 변경 | test 실패: 50,000원 경계 테스트에서 배송비가 붙음 |
| `35e1b36` | 같은 버그 재적용 후 main에 merge | test 실패 → **deploy skipped** (테스트 실패 시 배포 차단 확인) |
| `bf4c706` | revert | 전체 PASS |
| `f5e80b2` | `tests/test_pricing.py`에 `import os` 추가 | **lint만 실패**(F401 미사용 import, I001 import 정렬), test는 PASS |
| `14c12ce` | revert | 전체 PASS |

되돌릴 때는 직접 수정하지 않고 `git revert`를 사용해 실패 → 수정 과정이 커밋 로그에 남도록 했다.

## 6. 트러블슈팅

**① Pages 배포 404**
- 증상: `Failed to create deployment (status: 404) ... Ensure GitHub Pages has been enabled`
- 원인: 레포에 GitHub Pages가 활성화되어 있지 않음
- 해결: Settings → Pages → Build and deployment → Source를 **GitHub Actions**로 설정한 뒤 실패한 job 재실행

**② `No artifacts named "github-pages" were found`**
- 증상: `upload-pages-artifact`는 업로드에 성공했는데, 같은 job의 `deploy-pages`가 0.3초 뒤 아티팩트 목록을 조회해 앞 job의 coverage 아티팩트 2개만 찾음
- 원인: 방금 업로드한 아티팩트가 목록 API에 반영되기 전에 조회함
- 해결: 업로드(`build-pages`)와 배포(`deploy`)를 별도 job으로 분리하고 `needs`로 연결 (`fix(ci)` 커밋)

**③ VS Code에서 `Value 'github-pages' is not valid` 경고**
- 원인: GitHub Actions 확장이 레포의 실제 environment 목록과 비교하는데, Pages 활성화 전에는 `github-pages` environment가 없음
- 해결: Pages를 활성화하면 environment가 생성되어 경고가 사라짐 (워크플로 실행에는 영향 없음)

**④ 기존 `test_calculator.py` Ruff 실패**
- 원인: import 정렬(I001)과 함수 사이 빈 줄 부족(format)
- 해결: 로컬에서 `ruff check . --fix`, `ruff format .` 실행 후 커밋

---

name: Park Bumgun
date: 20260911
