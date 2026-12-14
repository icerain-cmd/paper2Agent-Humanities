# Paper2Humanities 설치 · Installation

[한국어](#한국어) · [English](#english)

> 실험 단계의 기능입니다. 아래 절차는 `feat/full-text-retrieval` 브랜치(검증 강화 PR #7 포함)를 기준으로 Windows 11(Python 3.14)과 Linux(Python 3.10·3.12)에서 확인했습니다.
> Experimental. Checked on the `feat/full-text-retrieval` branch (which includes PR #7) on Windows 11 with Python 3.14 and on Linux with Python 3.10 and 3.12.

---

## 한국어

### 1. 준비물

| 필요한 것 | 용도 | 비고 |
|---|---|---|
| Git | 저장소 받기 | |
| Python 3.10 이상 | 실행기·웹 서버 | Windows는 python.org 설치본 권장 |
| Codex CLI + ChatGPT 계정 로그인 | 발언 생성과 독립 검증 | 모델 호출은 **본인 계정의 사용량**을 씁니다 |
| (선택) Node.js | 개발용 UI 테스트 1건 | 일반 사용에는 필요 없음 |
| (선택) Playwright Chromium | 토론 결과 PDF 내보내기 | Markdown·JSON 내보내기에는 필요 없음 |

Codex 없이도 설치·테스트·웹 화면 열기는 됩니다. 실제 토론 발언과 PDF에서 statement 후보를 만드는 단계만 Codex가 필요합니다.

### 2. 저장소와 브랜치

```bash
git clone https://github.com/icerain-cmd/paper2Agent-Humanities.git
cd paper2Agent-Humanities
git switch feat/full-text-retrieval
```

`main`에는 아직 토론 실행기가 없습니다. 기능이 `main`에 병합되면 이 단계는 필요 없어집니다.

### 3. 가상환경과 패키지

Linux·macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r skills/paper2agent/paper2humanities/requirements.txt
```

Windows(PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r skills/paper2agent/paper2humanities/requirements.txt
```

추가 구성:

```bash
# 토론 결과 PDF 내보내기
pip install -r skills/paper2agent/paper2humanities/requirements-export.txt
python -m playwright install chromium

# 테스트 실행(개발자)
pip install -r skills/paper2agent/paper2humanities/requirements-dev.txt
```

### 4. Codex CLI 로그인

Codex CLI를 설치하고(설치 방법은 OpenAI Codex 문서 참조) 한 번 로그인합니다.

```bash
codex --version
codex login
```

실행기는 PATH의 `codex`를 찾습니다(Windows의 `codex.cmd`도 인식). PATH에 없으면 `~/.local/bin/codex`를 시도합니다.

### 5. 설치 확인

```bash
cd skills/paper2agent/paper2humanities
python -m pytest -q          # requirements-dev.txt 설치 시
```

확인 당시 결과: Linux 224 passed / 2 skipped, Windows 221 passed / 5 skipped(POSIX 전용 테스트와 선택 구성 미설치에 따른 skip). 테스트는 임시 폴더에 기록하므로 실제 세션 저장소를 건드리지 않습니다.

### 6. 첫 토론(명령행)

저장소 루트에서:

```bash
python skills/paper2agent/paper2humanities/scripts/run_live_debate.py \
  --agents benjamin-artwork-v2 lee-aura-2019 \
  --topic "기술적 복제와 아우라의 변형은 어떻게 이해해야 하는가?" \
  --turns 6 \
  --json-out debate-result.json
```

| 옵션 | 뜻 | 기본값 |
|---|---|---|
| `--agents` | 참여 Agent ID 2개 이상 | 필수 |
| `--topic` | 토론 쟁점 | 필수 |
| `--turns` | **세션 전체** 발언 수(마지막 몇 턴은 CLOSING에 예약) | 8 |
| `--model` | Codex 모델 ID | `gpt-6-sol` |
| `--json-out` | 전체 기록 JSON 저장 경로 | 없음 |
| `--no-verify` | 독립 검증 호출 끄기(비용 절약용, 연구용 비권장) | 검증 켜짐 |

턴마다 발언 1회 + 검증 1회, 즉 약 두 번의 모델 호출이 일어납니다. 6턴이면 대략 12회입니다.

### 7. 웹 화면

```bash
python skills/paper2agent/paper2humanities/scripts/serve_debate_api.py --host 127.0.0.1 --port 8765
```

브라우저에서 `http://127.0.0.1:8765/debate`를 엽니다. 여기서 Agent 선택, 토론 진행·개입·재개, Markdown/JSON/PDF 내보내기, 새 Agent 등록(Agent JSON 또는 논문 PDF)을 할 수 있습니다.

환경변수:

| 변수 | 용도 |
|---|---|
| `P2H_DATA_DIR` | 세션 DB·등록 Agent·업로드 PDF 저장 위치. 기본값은 스킬 폴더 안의 `agent_store/`. 저장소 밖 경로를 권장합니다 |
| `P2H_AUTH_USER`, `P2H_AUTH_PASSWORD` | 둘 다 지정하면 `/healthz`를 제외한 모든 요청에 Basic 인증 적용 |
| `P2H_PAGE_CORPUS_DIR` | 전문 검색용 `<paper_id>.pages.json` 폴더(아래 8절) |

**외부 공개 주의:** 이 서버는 개인 연구용입니다. `0.0.0.0`으로 열거나 인터넷에 노출하려면 반드시 인증 변수를 설정하고 TLS 역방향 프록시 뒤에 두십시오(`docs/SECURE_REMOTE_ACCESS.md`). 서버를 이용하는 모든 사람의 토론이 **서버 주인의 Codex 계정**으로 호출됩니다.

### 8. 논문 전체 검색(선택)

토론 Agent는 기본적으로 검토·승인된 statement만 근거로 씁니다. 원문 PDF가 있으면 전문을 페이지 단위로 색인해, 승인 statement가 없는 페이지도 "미검토 원문 구절"로 찾게 할 수 있습니다.

```bash
python skills/paper2agent/paper2humanities/scripts/build_page_corpus.py \
  --agent skills/paper2agent/paper2humanities/fixtures/lee-aura-2019-agent.json \
  --pdf /path/to/원문.pdf \
  --out-dir ~/p2h-corpus
export P2H_PAGE_CORPUS_DIR=~/p2h-corpus      # Windows: $env:P2H_PAGE_CORPUS_DIR="$HOME\p2h-corpus"
```

- PDF의 SHA-256이 Agent에 기록된 원문 해시와 같아야 합니다. 다른 판본·재출력본은 거부됩니다.
- 저장소의 샘플 Agent에는 저작권 때문에 원문 텍스트가 들어 있지 않습니다. 전문 검색을 쓰려면 원문 PDF를 직접 갖고 있어야 합니다.
- 웹 화면에서 PDF로 새로 만든 Agent는 전문 색인이 자동으로 포함됩니다.
- 생성된 `*.pages.json`은 원문 텍스트를 담으므로 저장소에 커밋하지 마십시오(`.gitignore` 처리됨).
- 자세한 설계: `docs/FULL_TEXT_RETRIEVAL.md`.

### 9. Windows 참고

- 모든 파일을 UTF-8로 읽고 쓰므로 한국어 Windows(cp949)에서도 별도 설정이 필요 없습니다.
- 토론 중 Codex 프로세스는 프로세스 트리 단위로 정리됩니다(`taskkill /T`).
- 바이러스 백신이 임시 파일을 잡고 있으면 저장 단계에서 잠시 재시도합니다.

### 10. 자주 생기는 문제

| 증상 | 원인·조치 |
|---|---|
| 모든 턴이 "발언을 보류합니다" + `ModelRuntimeUnavailable` | Codex 미설치 또는 PATH 누락. `codex --version` 확인 |
| 모델 호출 오류 | `codex login` 재실행, 계정의 모델 사용 가능 여부·`--model` 확인 |
| PDF 내보내기 실패 | `requirements-export.txt` 설치와 `python -m playwright install chromium` |
| 전문 검색이 켜지지 않음 | `http://127.0.0.1:8765/api/debate/agents`에서 해당 Agent의 `full_text_problem` 확인(대개 해시 불일치나 파일 이름 오류) |
| PDF 업로드가 품질 검사에서 막힘 | 스캔 PDF. 텍스트 레이어가 있는 PDF 필요 |

---

## English

### 1. What you need

| Requirement | Used for | Notes |
|---|---|---|
| Git | Getting the repository | |
| Python 3.10 or newer | CLI runner and web server | On Windows, the python.org installer is recommended |
| Codex CLI, logged in with a ChatGPT account | Generating turns and verifying them | Model calls use **your own account's quota** |
| Node.js (optional) | One developer UI test | Not needed for normal use |
| Playwright Chromium (optional) | PDF export of debate results | Markdown and JSON export do not need it |

Installing, running the tests and opening the web UI work without Codex. Codex is needed only for debate turns and for drafting statement candidates from a PDF.

### 2. Repository and branch

```bash
git clone https://github.com/icerain-cmd/paper2Agent-Humanities.git
cd paper2Agent-Humanities
git switch feat/full-text-retrieval
```

`main` does not yet contain the debate runtime. Once it is merged, this step goes away.

### 3. Virtual environment and packages

Linux and macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r skills/paper2agent/paper2humanities/requirements.txt
```

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r skills/paper2agent/paper2humanities/requirements.txt
```

Optional extras:

```bash
# PDF export of debate results
pip install -r skills/paper2agent/paper2humanities/requirements-export.txt
python -m playwright install chromium

# Running the tests (developers)
pip install -r skills/paper2agent/paper2humanities/requirements-dev.txt
```

### 4. Codex CLI login

Install the Codex CLI (see OpenAI's Codex documentation) and log in once:

```bash
codex --version
codex login
```

The runner looks for `codex` on PATH, including `codex.cmd` on Windows, and falls back to `~/.local/bin/codex`.

### 5. Check the install

```bash
cd skills/paper2agent/paper2humanities
python -m pytest -q          # needs requirements-dev.txt
```

At the time of writing:
- Linux: 224 passed, 2 skipped.
- Windows: 221 passed, 5 skipped. The extra skips are POSIX-only tests and optional extras that were not installed.

Tests write to a temporary folder, so they never touch your real session store.

### 6. First debate (command line)

From the repository root:

```bash
python skills/paper2agent/paper2humanities/scripts/run_live_debate.py \
  --agents benjamin-artwork-v2 lee-aura-2019 \
  --topic "How should technical reproduction and the transformation of aura be understood?" \
  --turns 6 \
  --json-out debate-result.json
```

| Option | Meaning | Default |
|---|---|---|
| `--agents` | Two or more agent IDs | required |
| `--topic` | The question under debate | required |
| `--turns` | Total turns for the **whole session**; the last turns are reserved for CLOSING | 8 |
| `--model` | Codex model ID | `gpt-6-sol` |
| `--json-out` | Path for the full JSON record | none |
| `--no-verify` | Skip the independent verifier call. Saves calls; not recommended for research | verification on |

Each turn makes about two model calls: one to generate it and one to verify it. A 6-turn debate makes roughly 12.

### 7. Web interface

```bash
python skills/paper2agent/paper2humanities/scripts/serve_debate_api.py --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765/debate`. From there you can:
- choose agents;
- run, steer and resume debates;
- export to Markdown, JSON or PDF;
- register new agents from an agent JSON file or from a paper PDF.

Environment variables:

| Variable | Purpose |
|---|---|
| `P2H_DATA_DIR` | Where the session database, registered agents and uploaded PDFs are stored. The default is `agent_store/` inside the skill folder; a path outside the repository is recommended |
| `P2H_AUTH_USER`, `P2H_AUTH_PASSWORD` | When both are set, every request except `/healthz` requires HTTP Basic authentication |
| `P2H_PAGE_CORPUS_DIR` | Folder holding `<paper_id>.pages.json` files for whole-paper search (section 8) |

**Before exposing the server:** it is built for one researcher.
- If you bind to `0.0.0.0` or put it on the internet, set the auth variables and put it behind a TLS reverse proxy (`docs/SECURE_REMOTE_ACCESS.md`).
- Every user's debate runs on **the server owner's Codex account**.

### 8. Whole-paper search (optional)

By default, debate agents cite only reviewed, approved statements. If you have the source PDF, you can index its full text by page. Agents can then also find "unreviewed source passages" on pages that have no approved statement.

```bash
python skills/paper2agent/paper2humanities/scripts/build_page_corpus.py \
  --agent skills/paper2agent/paper2humanities/fixtures/lee-aura-2019-agent.json \
  --pdf /path/to/source.pdf \
  --out-dir ~/p2h-corpus
export P2H_PAGE_CORPUS_DIR=~/p2h-corpus      # Windows: $env:P2H_PAGE_CORPUS_DIR="$HOME\p2h-corpus"
```

- The PDF's SHA-256 must match the source hash recorded in the agent. Other editions and re-exported PDFs are rejected.
- The sample agents in the repository carry no source text, for copyright reasons. Whole-paper search needs your own copy of the source PDF.
- Agents built from a PDF in the web UI include the full-text index automatically.
- The generated `*.pages.json` files contain the source text. Do not commit them; they are already in `.gitignore`.
- Design details: `docs/FULL_TEXT_RETRIEVAL.md`.

### 9. Windows notes

- All files are read and written as UTF-8, so Korean Windows (cp949) needs no extra settings.
- Codex processes started by a debate are stopped as a whole process tree (`taskkill /T`).
- If antivirus software briefly locks a temporary file, saving retries for a moment.

### 10. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Every turn says it is withheld, with `ModelRuntimeUnavailable` | Codex is not installed or not on PATH. Check `codex --version` |
| Model call errors | Run `codex login` again. Check that your account can use the model passed to `--model` |
| PDF export fails | Install `requirements-export.txt` and run `python -m playwright install chromium` |
| Whole-paper search is not active | Open `http://127.0.0.1:8765/api/debate/agents` and read the agent's `full_text_problem`; usually a hash mismatch or a wrong file name |
| A PDF upload is blocked by the quality check | It is a scanned PDF. A PDF with a text layer is needed |
