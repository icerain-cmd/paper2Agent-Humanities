# Paper2Agent-Humanities 사용자 매뉴얼

> **상태:** 실험적 인문학 확장판입니다. 기본 Paper2Agent는 `main`에 있고, Paper2Humanities의 근거 기반 대화 기능은 Draft PR에서 개발·검증 중입니다(현재 실행 가능한 브랜치: `feat/full-text-retrieval`). 설치는 [INSTALL.md](INSTALL.md)를 보십시오. 연구 결과를 인용·출판하기 전에는 반드시 원문을 직접 확인하십시오.

## 1. 무엇을 위한 도구인가

Paper2Agent-Humanities는 논문을 단순 요약하는 대신 **각 논문을 자기 문헌 근거에 묶인 Paper Agent로 만들고 여러 논문의 주장·개념·해석을 대화시키는 연구 환경**입니다.

인문학 층은 다음을 구분합니다.

- `SOURCE_QUOTE`: 원문 직접 인용
- `AUTHOR_CLAIM`: 원문으로 확인되는 저자의 주장
- `INTERPRETATION`: 연구자의 해석
- `AI_SYNTHESIS`: AI가 여러 근거를 연결한 종합
- `CRITIQUE`: 비판
- `UNRESOLVED`: 근거 부족·충돌·미해결 문제

핵심은 **AI가 그럴듯하게 말하는 것보다 누가, 어느 문헌에서, 무엇을 실제로 말했는지를 먼저 보존하는 것**입니다.

## 2. 시작하기

### 요구 환경
Git, Python 3.10 이상, Codex CLI(ChatGPT 계정 로그인), 분석할 PDF 또는 원문이 필요합니다. Paper2Skill 단계를 쓰려면 Claude Code·Codex 등 skill/shell 지원 코딩 에이전트도 필요합니다. 패키지 설치와 실행 확인은 [INSTALL.md](INSTALL.md)에 정리되어 있습니다.

```bash
git clone https://github.com/icerain-cmd/paper2Agent-Humanities.git
cd paper2Agent-Humanities
```

안정적인 원본 기능은 루트 `README.md`와 `skills/paper2agent/SKILL.md`를 따르십시오. Paper2Humanities 실험 기능은 7절을 따르십시오.

### 권장 순서

1. 권위 있는 논문 원문을 확보합니다.
2. **Paper2Skill을 먼저** 사용해 ingest, 페이지 검토, source hash 확인을 수행합니다.
3. 검토된 source bundle에서 Paper Agent를 만듭니다.
4. 각 명제를 위 여섯 유형으로 구분합니다.
5. `AUTHOR_CLAIM`과 `SOURCE_QUOTE`의 페이지 근거를 검사합니다.
6. 다중 논문 연구에서는 **논문마다 별도 Paper Agent**를 유지합니다.
7. 비판·응답 후 원문 근거를 다시 확인합니다.
8. 종합과 연구질문은 AI 산출물로 취급하고 연구자가 최종 판단합니다.

## 3. 반드시 지킬 연구 경계

### 한 에이전트 = 한 문헌 코퍼스
Paper Agent는 자기 논문의 근거로만 저자를 대변해야 합니다. 다른 논문, 후대 저술, 웹 지식, 모델의 일반 지식을 몰래 섞지 마십시오.

### 판본을 합치지 않는다
같은 저자의 같은 글이라도 판본이 다르면 필요에 따라 독립 source로 관리합니다. 이 프로젝트의 Benjamin 실험도 V2와 V3를 별도 Paper Agent source로 유지했습니다.

### 저자의 주장과 해석을 분리한다
- “저자는 X라고 말한다.” → `AUTHOR_CLAIM`, 원문 근거 필요
- “이 대목은 X로 해석할 수 있다.” → `INTERPRETATION`
- “A와 B를 함께 보면 C가 보인다.” → `AI_SYNTHESIS`

좋은 AI 해석도 자동으로 저자의 주장이 되지 않습니다.

### 모르면 멈춘다
근거가 부족하거나 충돌하면 `UNRESOLVED`로 남깁니다. 빈칸을 그럴듯한 문장으로 채우지 않습니다.

## 4. 기본 연구 워크플로

### A. 한 논문 깊게 읽기
Agent에게 핵심 명제와 페이지, 직접 근거, 개념 정의, 논증의 전제와 결론, 명시적으로 말하지 않은 것, 해석이 필요한 지점을 요구하십시오. 목표는 요약이 아니라 **논증 지도**입니다.

### B. 두 논문 비교하기
공통 연구질문 하나를 정한 뒤 각 Agent가 자기 논문만 근거로 답하게 합니다. 비교 단계에서도 각 문장의 출처를 유지합니다.

### C. 논문 에이전트 토론
권장 흐름은 다음과 같습니다.

1. **POSITION** — 각 논문의 입장과 근거
2. **CRITIQUE** — 상대 입장의 전제·공백·긴장 지적
3. **REBUTTAL** — 자기 문헌 근거 안에서 응답
4. **REVISION** — 수정 가능한 지점과 유지할 지점 구분
5. **CLOSING** — 합의점, 잔여 이견, 새 연구질문

“벤야민이라면 이렇게 말했을 것이다” 같은 자유 역할극보다 **“이 판본에서 확인되는 근거에 따르면”**이라는 방식이 연구용으로 안전합니다.

### D. 2~3개 논문 토론
하나의 쟁점을 중심으로 발언시키고 source identity를 유지하십시오. synthesis agent는 심판이 아닙니다. 승패 대신 공통 문제, 잔여 차이, 문헌의 빈 공간, 추가 검증 주장, 후속 연구질문을 정리하게 합니다.

## 5. 인문학자가 슬기롭게 사용하는 방법

### 1) 내 논문을 먼저 공격하게 하라
자신의 논문을 Agent로 만들고 고전 또는 경쟁 이론의 Agent에게 비판하게 하십시오. 익숙해서 보이지 않던 전제와 개념적 비약을 발견하는 데 유용합니다.

### 2) ‘누가 옳은가’보다 ‘어디서 갈라지는가’를 물어라
인문학에서는 승패보다 **개념이 갈라지는 정확한 지점**이 더 중요한 연구 성과가 될 수 있습니다.

### 3) 아투라(Artura)의 순간을 기록하라
토론 중 예상하지 못한 연결이나 순간적 통찰이 나타나면 결론으로 즉시 채택하지 말고 연구 메모로 저장하십시오.

기록할 것:
- 어떤 문장·개념의 충돌에서 발생했는가
- 어떤 source가 계기였는가
- AI가 제안했는가, 연구자가 발견했는가
- 원문으로 검증 가능한가
- 어떤 추가 문헌이 필요한가

**통찰의 발생과 통찰의 검증은 별개의 단계입니다.**

### 4) 불일치를 보존하라
억지 합의를 요구하지 마십시오. 화해하지 않는 두 이론의 차이를 `UNRESOLVED`로 남기는 편이 더 생산적일 수 있습니다.

### 5) 답보다 질문을 생산하라
토론 끝에 다음을 물으십시오: 두 문헌이 답하지 않은 질문은 무엇인가? 같은 개념을 다르게 정의하는가? 한 이론이 다른 이론의 맹점을 드러내는가? 판본·시대 변화가 논증을 바꾸는가?

### 6) AI를 저자 시뮬레이터가 아니라 연구 환경으로 사용하라
Paper Agent는 실제 저자의 의식이나 의도를 재현하지 않습니다. **검토된 문헌을 근거로 제한된 발화를 생성하는 연구 인터페이스**입니다.

## 6. 연구 전 체크리스트

- [ ] 인용문과 페이지가 실제 원문과 일치하는가?
- [ ] `AUTHOR_CLAIM`이 해석을 저자의 말처럼 바꾸지 않았는가?
- [ ] 판본이 섞이지 않았는가?
- [ ] 다른 논문의 주장이 해당 저자의 주장으로 들어가지 않았는가?
- [ ] AI synthesis를 학계의 합의처럼 표현하지 않았는가?
- [ ] 반론에 대한 답이 해당 논문의 근거 안에 있는가?
- [ ] 근거 부족을 `UNRESOLVED`로 남겼는가?
- [ ] 새 연구질문의 선행연구·독창성을 별도로 검증했는가?
- [ ] 최종 해석과 판단을 연구자가 검토했는가?


## 7. 따라하기: 실제 Live Debate 실행

현재 토론 실행기, 웹 화면, 독립 검증, 논문 전체 검색은 `main`이 아니라 **`feat/full-text-retrieval` 브랜치**에 있습니다(Draft PR #7·#8). 설치는 [INSTALL.md](INSTALL.md)를 따르십시오. 아래는 설치를 마쳤다는 전제입니다.

### 7.1 저장소와 실험 브랜치 준비

```bash
git clone https://github.com/icerain-cmd/paper2Agent-Humanities.git
cd paper2Agent-Humanities
git switch feat/full-text-retrieval
pip install -r skills/paper2agent/paper2humanities/requirements.txt
codex login
```

Codex CLI가 설치되어 있고 본인 ChatGPT 계정으로 로그인되어 있어야 합니다. 모든 모델 호출은 그 계정의 사용량을 씁니다.

### 7.2 기본 제공 Paper Agent

| Agent ID | 문헌 |
|---|---|
| `benjamin-artwork-v2` | 벤야민, 「기술복제시대의 예술작품」 제2판 |
| `benjamin-artwork-v3` | 같은 글 제3판 |
| `lee-aura-2019` | 이용욱(2019), 「기술편집시대 아우라 연구의 방향성」 |

fixture 위치는 `skills/paper2agent/paper2humanities/fixtures/`입니다. 이 폴더의 `concept-aliases.json`(개념 동의어표)과 `lee-aura-2019-evidence-index.json`, `lee-aura-2019-phase2-agent.json`은 토론 Agent로 등록되지 않는 보조 자료입니다.

Benjamin V2와 V3는 서로 다른 판본이므로 별도 Agent로 유지됩니다. 질문이 다른 판본만 지정하면("제3판에서…") 그 Agent는 `EDITION_MISMATCH`로 답하지 않습니다. 두 판본을 비교하는 질문("제2판과 제3판의…")이면 각 판본 Agent가 자기 판본으로만 답합니다.

### 7.3 벤야민–이용욱 토론 실행

저장소 루트에서:

```bash
python skills/paper2agent/paper2humanities/scripts/run_live_debate.py \
  --agents benjamin-artwork-v2 lee-aura-2019 \
  --topic "기술적 복제와 아우라의 변형은 어떻게 이해해야 하는가?" \
  --turns 6 \
  --json-out debate-result.json
```

- `--turns`는 **세션 전체 발언 수**입니다. 각 Agent가 6번씩 말한다는 뜻이 아닙니다. 마지막 턴들은 CLOSING에 예약되므로 짧게 잡아도 마무리 발언이 남습니다. 기본값은 8입니다.
- `--model`의 기본값은 `gpt-6-sol`입니다. 계정에서 쓸 수 있는 다른 모델 ID를 줄 수 있습니다.
- 턴마다 발언 생성 1회와 독립 검증 1회가 호출됩니다. `--no-verify`로 검증을 끌 수 있지만, 그러면 모델의 자기 평가만 남으므로 연구용으로는 권장하지 않습니다.

### 7.4 결과 읽는 법

터미널에는 턴마다 Agent, 행동 유형, 발언, 근거, 검증 결과가 나옵니다.

```text
[3/6] lee-aura-2019 · CRITIQUE
...발언...
  evidence: LEE-S03@p5(printed p.112), lee-aura-2019-P0021@p7(printed p.114) [unreviewed passage]
  verification: PARTIAL
  verifier note: ...
```

**검증 상태**. 발언을 만든 모델과 별개로, 대화 이력 없이 근거만 받은 검증 호출이 판정합니다.

| 상태 | 뜻 | 연구자가 할 일 |
|---|---|---|
| `VERIFIED` | 인용한 근거가 발언을 직접 뒷받침함 | 그래도 원문 페이지로 확인 |
| `PARTIAL` | 일부만 뒷받침. 한정 문구(qualification)가 붙음 | 한정 문구를 읽고 근거가 닿지 않는 부분을 가려냄 |
| `UNVERIFIED` | 반박되지는 않았지만 확인도 안 됨 | 가설로만 취급 |
| `REJECTED` | 근거가 발언을 뒷받침하지 않아 **발언 보류** | 아래 "보류된 후보" 확인 |
| `ABSTAINED` | Agent가 근거 부족으로 스스로 발언하지 않음 | 정상 동작. 질문을 좁히거나 다른 문헌 필요 |

**보류된 후보**. 검증에서 떨어진 발언은 공개 본문 대신 "발언을 보류합니다"가 나오지만, 원래 후보 문장과 검증자의 거절 사유(`verifier note`)는 JSON 기록과 내보내기 파일에 남습니다. 왜 떨어졌는지 읽는 것이 그 자체로 유용한 연구 정보입니다. 근거가 약한 지점, 또는 Agent가 자기 문헌을 넘어 말하려 한 지점이기 때문입니다.

**미검토 원문 구절**. `[unreviewed passage]` 표시가 붙은 근거는 연구자가 승인한 statement가 아니라 원문 전문에서 찾아온 구절입니다(7.6). 이런 근거로는 해석(`INTERPRETATION`)만 할 수 있고, 저자의 주장(`AUTHOR_CLAIM`)이나 직접 인용(`SOURCE_QUOTE`)의 근거가 될 수 없습니다. `printed p.`는 학술지 인쇄 쪽수, `p`는 PDF 쪽 번호입니다. 논문에 인용할 때는 인쇄 쪽수를 원문에서 확인하십시오.

### 7.5 결과 저장과 연구노트 만들기

`--json-out`으로 저장한 JSON은 토론 세션의 연구 기록입니다. 원본을 보존하고 별도의 연구노트에서 다음을 기록하는 방식을 권장합니다.

```text
연구질문:
사용한 Agent / 판본:
브랜치·커밋 / 모델:
토론 세션 파일:
핵심 충돌:
가장 강한 반론:
보류된 후보와 거절 사유:
내 논문의 수정 필요 지점:
Artura 후보:
추가 원문 검증:
추가 선행연구:
최종 연구자 판단:
```

특히 **Artura 후보**는 토론 결과의 결론과 분리하십시오. 순간적 통찰은 연구 가설의 시작점이지 검증 완료된 지식이 아닙니다.

### 7.6 논문 전체 검색 켜기(선택)

기본적으로 Agent는 승인된 statement만 근거로 씁니다. Lee 2019의 41개 시험 질문 가운데 22개는 승인 statement가 없는 페이지를 겨냥했습니다. 41개 전체에서 정답 페이지를 근거로 가져온 비율은 statement만으로 37%, 원문 PDF를 페이지 단위로 색인해 함께 쓰면 93%였습니다.

```bash
python skills/paper2agent/paper2humanities/scripts/build_page_corpus.py \
  --agent skills/paper2agent/paper2humanities/fixtures/lee-aura-2019-agent.json \
  --pdf /path/to/원문.pdf --out-dir ~/p2h-corpus
export P2H_PAGE_CORPUS_DIR=~/p2h-corpus
```

PDF의 해시가 Agent에 기록된 원문과 같아야 하며, 다른 판본이나 재출력 PDF는 거부됩니다. 샘플 Agent에는 저작권 때문에 원문 텍스트가 들어 있지 않으므로 원문 PDF를 직접 갖고 있어야 합니다. 만들어진 `*.pages.json`에는 원문이 들어 있으니 공유·커밋하지 마십시오. 자세한 내용은 [FULL_TEXT_RETRIEVAL.md](FULL_TEXT_RETRIEVAL.md)를 보십시오.

### 7.7 웹 인터페이스 실행

```bash
python skills/paper2agent/paper2humanities/scripts/serve_debate_api.py --host 127.0.0.1 --port 8765
```

브라우저에서 `http://127.0.0.1:8765/debate`를 엽니다. Agent 선택, 토론 진행, 중간 개입, 중단된 세션 재개, Markdown/JSON/PDF 내보내기, 새 Agent 등록을 할 수 있습니다. 내보내기 파일에도 검증 상태, 검증자 메모, 보류된 후보, 인쇄 쪽수, 미검토 구절 표시가 들어갑니다.

세션 기록은 `P2H_DATA_DIR`(기본값: 스킬 폴더 안 `agent_store/`)에 저장됩니다. 저장소 밖 경로를 지정해 두는 편이 안전합니다. 다른 사람이 접속하게 하려면 `P2H_AUTH_USER`·`P2H_AUTH_PASSWORD`를 설정하고 TLS 뒤에 두십시오. 접속자의 토론도 모두 서버 주인의 Codex 계정으로 호출됩니다.

## 8. 내 논문을 Paper Agent로 추가하려면

여기서는 **자동화된 것과 아직 연구자가 해야 하는 것을 구분하는 것이 중요합니다.**

웹 화면의 **새 Scholarly Agent 등록 → 논문 PDF**에 초안 작성 흐름이 있습니다. 그러나 이 흐름이 만드는 것은 **검토용 초안**이지 검증이 끝난 Agent가 아닙니다.

### 8.1 웹 화면에서 PDF로 초안 만들기

1. **PDF**: 텍스트 레이어가 있는 PDF를 올립니다(최대 25MB). 스캔 PDF는 품질 검사에서 막힙니다.
2. **Extract**: 페이지별 텍스트 추출 품질을 확인합니다.
3. **Metadata**: 제목, 저자, Paper ID(`author-year-short-title` 형식), 연도, 학술지, DOI를 직접 확인·수정합니다.
4. **Statements**: Codex가 statement 후보를 만듭니다. 후보마다 유형과 페이지를 보고 승인하거나 버립니다. "고신뢰 Author Claim 승인" 버튼은 신뢰도 0.9 이상인 `AUTHOR_CLAIM` 후보를 한꺼번에 승인하는 편의 기능일 뿐이니, 승인 뒤에도 원문과 대조하십시오.
5. **Build → Register**: 승인한 후보로 Agent를 만들고 등록합니다. 이렇게 만든 Agent에는 전문 검색 색인이 자동으로 들어갑니다.

**주의.** 4단계의 후보 문장은 모델이 쓴 것입니다. 원문에 없는 표현이나 잘못된 페이지가 섞일 수 있습니다. 승인은 연구자가 원문을 읽고 하는 판단입니다.

### 8.2 Paper2Skill로 먼저 검증하는 길

원문의 페이지 정합성이 특히 중요하거나 PDF 품질이 낮으면, 웹 화면 대신 Paper2Skill의 source verification을 먼저 거치는 편이 안전합니다. 코딩 에이전트에게는 다음과 같이 요청할 수 있습니다.

```text
이 논문을 Paper2Skill로 처리해라.
페이지 검토와 source hash를 보존하고, 인문학 연구용 Paper Agent를 만들기 위한
reviewed source bundle을 준비해라. 저자 주장과 해석을 구분하고
확인할 수 없는 페이지나 주장은 만들어내지 마라.

논문: <PDF 또는 접근 가능한 원문>
작업 폴더: <PROJECT_DIR>
```

결과로 나온 Agent JSON은 웹 화면의 **Agent JSON** 탭으로 등록합니다.

### 8.3 Paper Agent의 최소 조건

새 Agent를 토론에 넣기 전에 최소한 다음이 있어야 합니다.

- 고유한 `paper_id / agent_id`
- 정확한 저자·논문·판본 정보와 원문 SHA-256
- 검토된 evidence index
- 근거 statement ID
- 실제 페이지 정보
- `AUTHOR_CLAIM`과 `INTERPRETATION`의 구분
- 허용된 corpus 범위

논문의 저자가 나 자신이라 해도 같은 기준을 적용하십시오.

### 8.4 등록 후 먼저 단독 검증

바로 다중 토론을 시작하지 말고 먼저 새 Agent에게 자기 논문에 대한 질문을 던집니다.

1. 핵심 명제 세 개와 근거 페이지를 제시하라.
2. 이 논문이 명시적으로 주장하지 않는 것을 세 가지 말하라.
3. 해석이 필요한 문장과 저자의 직접 주장을 구분하라.
4. 근거가 없는 질문에는 답하지 말고 `UNRESOLVED` 또는 abstain하라.

틀린 전제를 일부러 넣은 질문도 몇 개 던져 보십시오. Agent가 전제를 받아들이지 않고 바로잡거나 발언을 보류해야 정상입니다. 이 단계에서 잘못된 저자 귀속이나 가짜 페이지가 나오면 토론에 투입하지 마십시오.

### 8.5 두 Agent로 시작하고 세 Agent로 확장

처음에는 **2개 Agent + 하나의 명확한 쟁점**이 가장 좋습니다. 토론이 안정된 뒤 세 번째 논문을 추가하십시오.

좋은 주제:
- 두 논문의 핵심 개념이 정확히 어디에서 갈라지는가?
- A의 이론은 B가 설명하지 못하는 무엇을 설명하는가?
- B의 비판을 받아들이면 A의 어떤 명제가 수정되어야 하는가?

좋지 않은 주제:
- 누가 더 위대한가?
- 두 사람이라면 오늘날 AI를 어떻게 평가할까?
- 자유롭게 토론해라.

후자는 문헌 근거보다 역할극과 모델의 일반 지식이 개입할 가능성이 큽니다.

## 9. 토론을 논문 연구로 전환하는 법

Live Debate 자체가 연구 결과는 아닙니다. 다음 세 단계를 거쳐야 합니다.

**발견 → 검증 → 연구자 판단**

### 발견
Agent 간 충돌에서 새로운 연결, 반론, Artura 후보를 찾습니다.

### 검증
해당 턴의 evidence ID와 페이지를 실제 원문에서 다시 읽습니다. 필요하면 관련 선행연구를 추가 조사합니다.

### 연구자 판단
그 연결이 단순한 언어적 유사성인지, 실제 개념적 관계인지 판단합니다. 논문에 사용할 경우 AI 토론 문장을 그대로 권위로 인용하지 말고 원문과 선행연구를 근거로 자신의 논증을 다시 구성합니다.

이 과정을 거치면 Paper2Agent-Humanities는 ‘AI가 대신 논문을 쓰는 도구’가 아니라 **연구자가 문헌 사이의 마찰을 설계하고 새로운 질문을 발견하는 연구 환경**으로 기능합니다.

## 10. 현재 구현 상태와 인용

Paper2Humanities는 upstream core를 덮어쓰지 않는 sidecar 확장으로 개발 중입니다. 현재 `main`은 원본 Paper2Agent에 가깝고 Humanities 기능은 Draft PR에 단계적으로 쌓여 있습니다(2026년 12월 기준 `feat/full-text-retrieval`).

실제 모델로 확인한 범위와 한계:

- 틀린 전제를 넣은 질문 9개에서 Agent는 9개 모두 전제를 받아들이지 않았습니다. 5개는 공개(VERIFIED 3, PARTIAL 2), 4개는 보류되었습니다.
- 6턴 토론 시험에서는 POSITION 두 턴이 PARTIAL로 통과했지만, CRITIQUE·CLOSING 네 턴은 모델이 스스로 "근거 있음"이라 평가했는데도 독립 검증에서 모두 보류되었습니다. 주된 원인은 검증자가 상대 발언을 보지 못해 상대 입장을 요약한 문장까지 근거 없음으로 판정한 것이었습니다. 이 문제와, 틀린 전제 시험에서 드러난 부정문의 금지어 차단 문제를 이후 수정했지만, **수정 후 실제 모델로 다시 시험하지는 않았습니다.** 비판·마무리 턴이 여전히 자주 보류될 수 있습니다.
- 보류는 실패가 아니라 근거 경계가 작동한 결과입니다. 다만 보류가 많으면 토론이 짧아지므로, 쟁점을 좁히거나 전문 검색(7.6)을 켜 보십시오.

연구에 사용할 때는 원본 Paper2Agent/Nature 논문을 적절히 인용하고, Humanities 확장을 사용했다면 commit/branch, source 판본, 모델, 검증 사용 여부(`--no-verify`), 전문 검색 사용 여부, 프롬프트·프로토콜, 인간 검토 절차도 기록하십시오.

**AI가 생성한 토론은 문헌을 대체하지 않습니다. 가장 중요한 근거는 언제나 원문입니다.**
