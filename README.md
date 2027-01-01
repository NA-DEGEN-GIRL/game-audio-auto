# Game Audio Auto

게임용 효과음·환경음·대사·배경음악·노래를 만들고 편집·검수하는 스킬과 로컬 런타임입니다. Codex와 Claude 세션에서 씁니다. 3D 모델과 게임 효과를 만드는 [3d-asset-auto](https://github.com/NA-DEGEN-GIRL/3d-asset-auto)와 별도로 관리합니다. 두 저장소와 외부 도구의 관계는 [연결 관계도](https://github.com/NA-DEGEN-GIRL/3d-asset-auto#저장소와-연결-관계)에 있습니다.

공개 저장소에는 소스 코드·스킬·테스트만 포함됩니다. API 키, 개인 설정, 모델 가중치, 생성 음원, 카탈로그, 작업·청취 기록은 포함하지 않습니다. 키와 설정은 자신의 로컬 환경에서 구성합니다.

| 역할 | 구성 |
| --- | --- |
| 게임별 판단 | `game-audio` 스킬: 사운드 구성, 변주, 루프, 타이밍, 검수 |
| 효과음·환경음·배경음악 | 기본은 [AI Account Hub](https://github.com/NA-DEGEN-GIRL/ai-account-hub)의 `hub-soundgen` 스킬(OpenAI Sound). 완성된 WAV를 `import`로 가져와 편집·검수 |
| 짧고 자주 나는 소리 | 발소리·타격·줍기·클릭은 공개 무료 음원 약 16,000개에서 먼저 찾음. 이름을 가리고 들어 본 뒤 고르고, 맞는 것이 없으면 생성. [쓰는 법](.agents/skills/game-audio/references/free-sounds.md) |
| 사람 목소리 | 기본은 ElevenLabs v4. 캐릭터마다 목소리를 새로 설계하거나 공개 목소리 중 원어민을 고르고, 같은 voice ID로 상황별 연기를 생성. [만드는 법](.agents/skills/game-audio/references/elevenlabs-voices.md) |
| 가사가 있는 노래 | 기본은 ElevenLabs Music v2.5. 가사를 받거나 LLM이 씀. [만드는 법](.agents/skills/game-audio/references/music.md#songs-with-lyrics) |
| 이름을 말하면 쓰는 도구 | ElevenLabs: 효과음 Sound Effects v3, 배경음악 Music v2.5 / Gemini 3.8 Flash TTS: 목소리, 밀도 강화 후처리 기본 / 로컬(ZONOS3-Small): 단역 목소리, 크레딧 없음. [만드는 법](.agents/skills/game-audio/references/local-voices.md) |
| “알아서 해줘” | 소리마다 LLM이 도구를 직접 고르고 이유를 알림. [선택 규칙](.agents/skills/game-audio/SKILL.md#choose-the-tool) |
| 파일 형식 | 항상 WAV와 OGG를 함께 만듦. WAV는 원본·편집용, OGG는 용량이 중요한 게임용. [대상별 선택](.agents/skills/game-audio/references/review-integration.md#wav-or-ogg) |
| 듣고 검토하기 | 세션이 소리를 직접 들을 수 없으면 Hub의 `hub-audio-understanding` 스킬이 대신 들음. 화면과 맞춰야 하면 `hub-video-understanding`. [듣는 법](.agents/skills/game-audio/references/review-integration.md#listening) |
| 공통 후처리 | 원본 보관, WAV 변환, 트림·게인·페이드·루프 편집, 대사 밀도 강화, 반복 청취 파일 |
| 기록 | 작업 ID, 원본/결과 해시, 제공자·모델, 무료 음원의 주소와 출처 표기 문구, 편집 이력, 별도 청취·반복·통합 검수 |

## 흐름과 기본값

따옴표 안의 말을 하면 그 길로 갑니다. 아무 말이 없으면 “기본”으로 표시한 길로 갑니다.

```text
요청
 │
 ▼
[LLM] 어떤 사건의 소리인지, 길이와 분위기를 정함
 │
 │  소리 종류마다 정해진 기본 도구
 ├─ 짧고 자주 나는 효과음 ──── 무료 음원 검색 → 들어 보고 한 묶음을 고름 → 없으면 hub-soundgen
 ├─ 그 밖의 효과음, 환경음 ─── hub-soundgen (기본) / "ElevenLabs로" / "무료 소리로"
 ├─ 배경음악 (연주곡) ──────── hub-soundgen (기본, 180초까지) / "ElevenLabs로"
 ├─ 가사가 있는 노래 ───────── ElevenLabs Music (기본): 받은 가사 그대로, 없으면 LLM이 씀
 ├─ 대사, 내레이션 ─────────── ElevenLabs v4 (기본) / "Gemini로" / "로컬로"
 │   ├ 이름 있는 캐릭터 ────── 설명대로 목소리 후보 3개 → 사용자나 LLM이 하나를 골라 저장하고 계속 씀
 │   ├ 행인, 내레이션 ──────── 공개 목소리 중 그 언어의 원어민
 │   ├ 외침처럼 격한 대사 ──── 누구에게 어떤 순간에 하는 말인지 정함 → 3번 만들어 문제 있는 것을 빼고 하나를 전달
 │   └ "로컬로" ────────────── comfy-bridge → 내 GPU 서버의 ZONOS3. 단역용, 사투리는 그 사투리로 말한 녹음이 필요
 │
 │  고르는 방식을 바꾸는 말
 ├─ "알아서" ───────────────── 소리마다 LLM이 직접 고름 → 무엇을 왜 골랐는지 알려 줌
 ├─ 이미 채택한 목소리 ─────── 그 목소리와 모델을 유지
 │
 └─ 기존 음원 ──────────────── 가져오기
 │
 ▼
[편집] 자르기 · 음량 · 페이드 · 루프 → 새 버전 저장, 원본은 보관   ◀── ↩ 는 여기로 돌아옴
 │
 ▼
[검토] 수치 측정 → 전달하기 전에 실제로 들어 봄
 │
 ├─ 직접 들을 수 있음 ──────── 세션이 들음
 ├─ 직접 못 들음 ───────────── hub-audio-understanding: 듣는 AI에게 여러 파일을 한 번에 맡김
 │   ├ 대사 ────────────────── 대본 없이 감정 확인 → 대본과 비교 → 의심되는 단어만 다시
 │   ├ 효과음 ──────────────── 무슨 소리로 들리는지, 잘린 곳과 잡음, 빠진 단계
 │   └ 배경음, 음악 ────────── 무슨 소리로 들리는지, 루프 이음매, 튀는 소리, 분위기
 ├─ 화면과 맞춰야 함 ───────── hub-video-understanding: 소리를 켠 영상으로 확인
 ├─ 외부로 못 보냄 ─────────── 검토 안 함으로 표시하고, 사용자가 들을 파일을 전달
 │
 ├─ 어색함 ─────────────────── 편집으로 고치거나 ↩ 요청한 범위 안에서 다시 만듦
 └─ 합격 ───────────────────── WAV + OGG와 재생 정보 전달
```

**로컬 모델은 목소리에만 있습니다.** 이 런타임에는 모델을 설치하지 않습니다. 3D 모델 생성처럼 내 GPU 서버에 올려 [`comfy-bridge`](https://github.com/NA-DEGEN-GIRL/comfy-bridge)로 부르고, 결과를 가져와 편집합니다. 효과음과 음악용 로컬 모델(ACE-Step, Stable Audio)은 실제로 쓰이지 않아 뺐습니다. 전에 만든 음원은 그대로 읽고 편집할 수 있습니다.

## 시작하기

FFmpeg가 필요합니다. 이 컴퓨터에 GPU나 생성 모델은 필요 없습니다.

```powershell
uv sync --locked --python 3.12
uv run --no-sync python -m game_audio.cli doctor
uv run --no-sync python -m game_audio.cli plan .work/request.json
uv run --no-sync python -m game_audio.cli generate .work/request.json --async
```

키는 쓰는 도구의 것만 준비합니다. 파일에는 키 한 줄만 넣고, 채팅·요청 JSON·Git에는 넣지 않습니다.

| 도구 | 쓰는 소리 | 키 파일 | 환경변수 | 생성 없이 확인 |
| --- | --- | --- | --- | --- |
| ElevenLabs | 목소리와 노래의 기본. 이름을 말하면 다른 소리도 | `.secrets/elevenlabs_api_key` | `ELEVENLABS_API_KEY` | `doctor --online` |
| Gemini | “Gemini로”라고 한 목소리, 이미 Gemini로 만든 캐릭터 | `.secrets/gemini_api_key` ([발급](https://aistudio.google.com/api-keys)) | `GEMINI_API_KEY`, `GOOGLE_API_KEY` | `gemini-voices` |
| `hub-soundgen` | 효과음·환경음·배경음악의 기본 | 없음. [Account Hub](https://github.com/NA-DEGEN-GIRL/ai-account-hub) 연결이 필요 | 없음 | 그 스킬의 안내를 따름 |
| `hub-audio-understanding` | 만드는 도구가 아니라 완성된 소리를 듣는 도구 | 없음. 같은 Account Hub 연결을 씀 | 없음 | 그 스킬의 안내를 따름 |
| 로컬 (ZONOS3-Small) | “로컬로”라고 한 목소리 | 없음. GPU 서버에 연결된 [`comfy-bridge`](https://github.com/NA-DEGEN-GIRL/comfy-bridge) 1.17.0 이상이 필요 | 없음 | `comfy-bridge capabilities` |

키가 없으면 필요하다고 알리고 멈춥니다. 다른 제공자로 바꾸지 않습니다. `only_local`로 두면 이 런타임의 모든 생성을 막고 Hub도 쓰지 않습니다. 듣는 일도 사용자에게 맡깁니다. 가져오기와 편집, 내 서버에서 만드는 로컬 목소리는 됩니다.

ElevenLabs 플러그인을 설치했다고 인증까지 된 것은 아닙니다. 실제로 인증된 도구가 있으면 키를 다시 요구하지 않고 쓰며, 그 결과는 `import`로 가져옵니다.

| 문서 | 내용 |
| --- | --- |
| [간단 설명서](.agents/skills/game-audio/references/quick-manual.ko.md) | 말로 정할 수 있는 것들. `$game-audio 설명서`라고 입력해도 나옵니다. 생성이나 키 조회는 하지 않습니다 |
| [SKILL.md](.agents/skills/game-audio/SKILL.md) | 에이전트가 따르는 규칙 |
| [runtime.md](.agents/skills/game-audio/references/runtime.md) | 정확한 명령과 요청 예시 |
| [설치 안내](.agents/skills/game-audio/references/execution-setup.ko.md) | SSH/Linux에서 쓰기. 스킬 문서만 복사해서는 안 되고 런타임·FFmpeg·키도 그 컴퓨터에 있어야 합니다 |

## 무료 음원

발소리처럼 짧고 자주 나는 소리는 여러 번 녹음한 묶음이 필요합니다. 이런 소리는 공개 음원에 이미 좋은 묶음이 많아서 먼저 찾아봅니다. 음원을 올리지 않고 키도 필요 없습니다.

| 단계 | 명령 |
| --- | --- |
| 이름으로 찾기 | `free-search step,footstep stone,concrete --min-takes 4` |
| 받아서 재고, 이름을 가린 청취용 파일 만들기 | `free-get ID --takes 1-5 --output 폴더` |
| 고른 것만 가져오기 | `free-import ID --name step_stone --takes 1-3,5 --trim --peak-db -6` |

- **이름만 믿지 않습니다.** 시험에서 이름으로 고른 24개 중 확실히 맞은 것은 9개 정도였습니다. 그래서 이름을 가리고 들어 본 뒤 고릅니다.
- **한 소리는 한 묶음에서 고릅니다.** 여러 묶음을 섞으면 같은 무기나 같은 사람의 발소리로 들리지 않습니다.
- **상자 열기처럼 단계가 이어지는 소리나 구체적인 장면은 생성이 낫습니다.** 늑대, 말, 물레방아, 주막, 국악기는 무료 음원에 쓸 만한 것이 거의 없었습니다.
- **출처 표기가 필요 없는 음원이 기본입니다.** 표기가 필요한 묶음은 `--with-credit`을 붙일 때만 나오고, 게임에 넣을 문구가 결과와 기록에 함께 남습니다.

자주 나는 소리에 필요한 녹음 수, 동시에 울리는 수와 간격, 중요한 소리에서 음악을 낮추는 값은 [소리 설계 안내](.agents/skills/game-audio/references/sound-design.md#repeated-sounds)에 있습니다.

## 목소리

캐릭터 대사와 내레이션 모두 **ElevenLabs v4가 기본**입니다. 자세한 방법은 [ElevenLabs 음성 안내](.agents/skills/game-audio/references/elevenlabs-voices.md)에 있습니다.

| 하고 싶은 것 | 이렇게 말하면 | 쓰는 명령 |
| --- | --- | --- |
| 새 캐릭터 목소리 | “60대 대장장이, 낮고 거친 목소리로 만들어줘” | `voice-create`로 후보 세 개를 만들고 `voice-keep`으로 하나를 저장. 저장할 때 계정의 목소리 자리를 하나 씀 |
| 직접 듣고 고르기 | “후보 들려줘, 내가 고를게” | `scripts/voice_candidates.py 이름…`이 여는 웹페이지에서 듣고 번호로 답함. 고르기 전에는 대사를 만들지 않음 |
| 다른 후보로 바꾸기 | “아까 1번 후보로 바꿔줘” | `voice-keep 이름 --preview 1 --as 새이름`. 후보를 다시 만들지 않지만 목소리 자리를 하나 더 씀 |
| 기존 목소리 바꾸기 | “이 목소리를 조금 더 늙고 거칠게” | `base_voice`를 적은 `voice-create`. 원래 목소리는 그대로 남음 |
| 공개 목소리에서 고르기 | “한국어 원어민 중에서 골라줘” | `library-voices --locale ko-KR` |
| 대사 만들기 | “그 목소리로 이 대사를 외치듯이” | `generate`. 고정된 음색은 목소리에, 그때의 감정은 대사마다 지시 |

새 목소리를 **누가 고르는지**는 말하기에 달려 있습니다. “내가 고를게”라고 하면 답을 기다리고, “알아서 해줘”라고 하면 LLM이 골라 대사까지 만든 뒤 이유를 알려 줍니다. 아무 말이 없으면 주연이거나 계속 나올 캐릭터, 한 번에 다섯 줄 이상 말하는 캐릭터는 먼저 물어보고, 나머지는 LLM이 고르되 다른 후보도 함께 보여 줍니다. 누가 왜 골랐는지는 `voice-decide`로 남기고, 저장한 목소리의 샘플은 나중 대사가 같은 사람으로 들리는지 비교하는 기준이 됩니다. [자세한 규칙](.agents/skills/game-audio/references/elevenlabs-voices.md#who-chooses)

모든 대사에는 짧은 연기 지시를 넣습니다. 외침이나 울음만이 아니라 평범한 말에도 누구에게 어떤 태도로 말하는지 적어야 국어책 읽는 소리가 되지 않습니다.

만든 대사는 감정과 발음을 나누어 검토합니다. 세션이 직접 듣지 못하면 `hub-audio-understanding`에 맡깁니다. 대본 없이 먼저 들려줘 의도한 감정으로 들리는지 보고, 그다음 대본과 비교하고, 의심되는 단어는 따로 다시 듣습니다. [검토 기준](.agents/skills/game-audio/references/review-integration.md#listening-to-a-spoken-line)

여러 번 만든 대사에서 듣는 AI가 하는 일은 **문제 있는 녹음을 빼는 것**입니다. 감정이 다르거나, 발음이 깨졌거나, 넣으라고 한 웃음이나 울음이 없거나, 다른 사람처럼 들리는 경우입니다. 힘이 조금 약한 정도로는 빼지 않습니다. 남은 것이 비슷하면 LLM이 하나를 골라 그대로 진행하고 비슷했다고 알려 줍니다. “녹음도 내가 고를게”라고 하면 남은 녹음을 들려줍니다. 쓰지 않은 녹음도 보관하므로 나중에 바꿀 수 있습니다. [고르는 규칙](.agents/skills/game-audio/references/review-integration.md#choosing-among-takes)

이미 채택한 캐릭터는 기본값이 바뀌어도 제공자·모델·목소리를 그대로 씁니다. 목소리의 voice ID·설계문·샘플과 대사 WAV를 함께 보관합니다.

**Gemini 목소리**는 “Gemini로”라고 하면 씁니다. 만드는 법은 [Gemini 음성 안내](.agents/skills/game-audio/references/gemini-voices.md)에 있고, ElevenLabs와 다른 점은 다음과 같습니다.

- Gemini는 **목소리를 설계할 때 나온 샘플의 말투를 모든 대사에서 따라 합니다.** 샘플 대사는 정할 수 없습니다. 그래서 인물 설명은 늘 같은 특징만 한두 문장으로 쓰고, 샘플이 더듬거나 숨소리가 크거나 다른 언어로 나오면 다시 설계합니다.
- 대사에 **밀도 강화** 후처리가 기본으로 들어갑니다. 원본은 따로 보관하고 `dialogue_processing: "none"`으로 끌 수 있습니다. [기존 음원에 적용](.agents/skills/game-audio/references/runtime.md#dialogue-density-finishing)할 수도 있습니다. ElevenLabs 대사에는 자동으로 적용하지 않습니다.
- 직접 만든 목소리는 **마지막으로 쓴 날부터 1년 뒤 삭제**됩니다. 대사를 만들 때마다 기한이 다시 1년으로 늘어납니다. 삭제된 목소리는 보관한 WAV로 되살릴 수 없습니다.

**로컬 목소리**는 “로컬로”라고 하면 쓰고, “알아서 해줘”라고 하면 단역에 쓸 수 있습니다. 만드는 법은 [로컬 음성 안내](.agents/skills/game-audio/references/local-voices.md)에 있습니다.

- 크레딧과 키가 들지 않고 목소리가 일정합니다. 가끔 자음이 뭉개지므로 녹음마다 단어를 확인합니다. **행인·경비병·상점 주인·안내 음성 같은 단역**에 알맞습니다.
- **저장한 녹음이 결과를 정합니다.** 새 대사는 그 녹음의 억양과 말투를 따라 합니다. 설명만으로 지은 목소리는 웃음·속삭임·울음이 평소 말투에 가깝고 사투리 억양이 옅습니다.
- **사투리 인물에는 그 사투리로 말한 녹음이 필요합니다.** 15초 이하로 자른 녹음과 그 대사로 저장하면 평범한 말의 억양이 살아납니다. 속삭임에서는 여전히 옅습니다. 말한 사람의 허락을 받은 녹음만 쓰세요.
- 주연과 중요한 장면은 ElevenLabs가 낫습니다. 로컬은 한국어와 영어만 됩니다.
- 외침·속삭임·울음에는 장면 설명과 함께 대사 앞에 `[shouts]`, `[whispers]`, `[crying]`을 붙입니다. 같은 지시라도 태그가 있을 때 속삭임과 울음이 훨씬 살아났습니다.
- 계속 나올 인물은 평소 말투를 고르고, 그 목소리로 외침과 조용한 말을 만들어 셋을 한 목소리로 저장합니다. 저장한 폴더는 공개하지 않습니다.

## 요청 파일

`provider`를 적지 않거나 `"auto"`로 두면 소리 종류의 기본 도구가 정해집니다.

| 요청 | 결과 |
| --- | --- |
| 대사 (`kind: "dialogue"`) | ElevenLabs v4. 저장된 Gemini 목소리(`voice_…`)를 적으면 Gemini |
| 가사가 있는 노래 (`kind: "music"`, `instrumental: false`) | ElevenLabs Music v2.5 |
| 효과음·환경음·연주곡 | 런타임이 만들지 않고 `hub-soundgen`을 쓰라고 알림. ElevenLabs로 만들려면 `provider: "elevenlabs"` ([배경음악 예시](.agents/skills/game-audio/references/runtime.md#elevenlabs-bgm-v25)) |

목소리를 새로 만드는 요청에는 기본값이 없으므로 `provider`를 꼭 적습니다. ElevenLabs가 2027년 1월 31일에 `music_v1`, 3월 1일에 `eleven_text_to_sound_v2`를 없애므로 새 작업에는 쓰지 않습니다.

Gemini·ElevenLabs 음원 생성은 일시적인 HTTP 500·502·503·504·429에 기본 2회 재시도합니다. 시도 기록이 작업에 남아 재개해도 횟수가 다시 시작되지 않습니다. `max_retries: 0`으로 끌 수 있습니다. 응답을 잃은 요청은 다시 보내지 않고 기존 결과를 먼저 확인합니다. 목소리 만들기와 저장은 자동으로 재시도하지 않습니다. 자세한 내용은 [재시도와 복구](.agents/skills/game-audio/references/retries.md)에 있습니다.

호출이 성공했다고 소리가 좋은 것은 아니므로 청취 결과는 누가 어떻게 들었는지와 함께 따로 기록합니다. Hub로 들려주면 그 음원과 질문이 해당 AI 서비스(기본 GPT)로 전송됩니다.

## 테마파크 비교 플레이어

플레이어는 선택 기능이며, 기존에 생성한 로컬 음원과 카탈로그가 필요합니다. 새로 복제한 저장소에는 데모 음원·카탈로그가 없으므로 생성 CLI부터 사용하거나, 자신의 카탈로그를 `--catalog PATH`로 지정해 실행합니다.

`Open Audio Player.cmd`를 실행하면 저장된 음원을 바로 비교할 수 있습니다. 재생 중인 서버가 있으면 그대로 사용하며, 기본 주소는 `http://127.0.0.1:8767`입니다.

```powershell
powershell.exe -NoProfile -File scripts/open_comparison.ps1
# 브라우저를 열지 않고 서버만 시작 / 재사용
powershell.exe -NoProfile -File scripts/open_comparison.ps1 -NoOpen
```

BGM·군중·급강하·보스 BGM 탭, 생성된 후보 선택, 제공자별 재생, 순서대로 비교 재생, 반복, 볼륨 및 원본/비교 음량 전환을 제공합니다. `/?category=boss`로 보스 곡을 바로 열 수 있습니다. 다른 음원을 재생하면 기존 재생은 멈춥니다. 음량 조정은 별도 미리듣기 파일에만 적용합니다. 원본 WAV도 저장할 수 있습니다.

서버는 이 PC의 루프백 주소에서 명시한 카탈로그의 음원만 읽습니다. 키, 생성 API, 임의 경로 접근은 웹 화면에 노출하지 않습니다. 카탈로그는 `.assets/deliveries/themepark-comparison-20260915/catalog.json`이며, 완료된 생성·가져오기 작업은 `scripts/add_comparison_job.py JOB_ID bgm|crowd|drop|boss`로 검증·추가합니다. 개별 가져오기 작업은 `--candidate-start B`처럼 후보 위치를 지정할 수 있습니다. 기존 위치에 다른 작업을 덮어쓰지 않습니다. 새 음원은 재생을 방해하지 않는 시점에 자동 반영됩니다. 다른 카탈로그는 `scripts/serve_comparison.py --catalog PATH --port PORT`로 열 수 있습니다.

## 검증

```powershell
uv run --no-sync ruff check src scripts tests .agents/skills/game-audio/scripts
uv run --no-sync pytest -q
```

테스트는 합성 오디오 파일·모의 API를 사용하며 유료 요청을 보내지 않습니다. 실제 Windows 백그라운드 편집 작업도 검사합니다. 이 테스트 결과는 모델의 자연스러운 음질을 입증하지 않습니다.
