# Game Audio Auto

게임용 효과음·환경음·대사·배경음악·노래를 만들고 편집·검수하는 Codex 스킬과 로컬 런타임입니다. 3D 모델과 게임 효과를 만드는 [3d-asset-auto](https://github.com/NA-DEGEN-GIRL/3d-asset-auto)와 별도로 관리합니다. 두 저장소와 외부 도구의 관계는 [연결 관계도](https://github.com/NA-DEGEN-GIRL/3d-asset-auto#저장소와-연결-관계)에 있습니다.

공개 저장소에는 소스 코드·스킬·테스트만 포함됩니다. API 키, 개인 설정, 모델 가중치, 생성 음원, 카탈로그, 작업·청취 기록은 포함하지 않습니다. 키와 설정은 자신의 로컬 환경에서 구성합니다.

| 역할 | 구성 |
| --- | --- |
| 게임별 판단 | `game-audio` 스킬: 사운드 구성, 변주, 루프, 타이밍, 검수 |
| 효과음·환경음·배경음악 | 기본은 [AI Account Hub](https://github.com/NA-DEGEN-GIRL/ai-account-hub)의 `hub-soundgen` 스킬(OpenAI Sound). 완성된 WAV를 `import`로 가져와 편집·검수 |
| 사람 목소리 | 기본은 Gemini 3.8 Flash TTS: 같은 voice ID로 상황별 연기 생성, 밀도 강화 후처리 기본 |
| 가사가 있는 노래 | 기본은 ElevenLabs Music v2.5. 가사를 받거나 LLM이 씀. [만드는 법](.agents/skills/game-audio/references/music.md#songs-with-lyrics) |
| ElevenLabs | 노래 말고도 이름을 말하면 사용. 효과음 Sound Effects v3, 배경음악 Music v2.5, 음성 Eleven v3(v4는 직접 지정) |
| “알아서 해줘” | 소리마다 LLM이 도구를 직접 고르고 이유를 알림. [선택 규칙](.agents/skills/game-audio/SKILL.md#choose-the-tool) |
| 파일 형식 | 항상 WAV와 OGG를 함께 만듦. WAV는 원본·편집용, OGG는 용량이 중요한 게임용. [대상별 선택](.agents/skills/game-audio/references/review-integration.md#wav-or-ogg) |
| 공통 후처리 | 원본 보관, WAV 변환, 트림·게인·페이드·루프 편집, 대사 밀도 강화, 반복 청취 파일 |
| 기록 | 작업 ID, 원본/결과 해시, 제공자·모델, 편집 이력, 별도 청취·반복·통합 검수 |

## 흐름과 기본값

따옴표 안의 말을 하면 그 길로 갑니다. 아무 말이 없으면 “기본”으로 표시한 길로 갑니다.

```text
요청
 │
 ▼
[LLM] 어떤 사건의 소리인지, 길이와 분위기를 정함
 │
 │  소리 종류마다 정해진 기본 도구
 ├─ 효과음, 환경음 ─────────── hub-soundgen (기본) / "ElevenLabs로"
 ├─ 배경음악 (연주곡) ──────── hub-soundgen (기본, 180초까지) / "ElevenLabs로"
 ├─ 가사가 있는 노래 ───────── ElevenLabs Music (기본): 받은 가사 그대로, 없으면 LLM이 씀
 ├─ 대사, 내레이션 ─────────── Gemini TTS + 밀도 강화 (기본) / "ElevenLabs로"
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
[검토] 수치 측정 + 들을 수 있으면 직접 청취
 │
 ├─ 어색함 ─────────────────── 편집으로 고치거나 ↩ 요청한 범위 안에서 다시 만듦
 └─ 합격 ───────────────────── WAV + OGG와 재생 정보 전달
```

**로컬 생성 모델은 없습니다.** ACE-Step, Stable Audio, Qwen은 실제로 쓰이지 않아 뺐습니다. 전에 만든 음원은 그대로 읽고 편집할 수 있습니다. 나중에 쓸 만한 모델이 나오면 이 런타임에 설치하지 않고, 3D 모델 생성처럼 ComfyUI 서버에 올려 [`comfy-bridge`](https://github.com/NA-DEGEN-GIRL/comfy-bridge)로 부르는 것을 원칙으로 합니다.

플러그인 설치만으로 모든 생성 도구의 인증이 완료됐다고 가정하지 않습니다. 확인한 ElevenLabs 생성 스킬은 API 키를 요구합니다. 실제로 인증된 도구가 제공되면 별도 키를 다시 요구하지 않고 활용할 수 있습니다.

사용 안내는 [.agents/skills/game-audio/SKILL.md](.agents/skills/game-audio/SKILL.md), 정확한 명령과 예시는 [runtime.md](.agents/skills/game-audio/references/runtime.md)에 있습니다.

Codex에서 **`$game-audio 설명서`**라고 입력하면 기본 도구와 목소리·감정·노래·후처리·출력 옵션을 [간단 설명서](.agents/skills/game-audio/references/quick-manual.ko.md)로 안내합니다. 설명서 요청만으로 생성하거나 키를 조회하지 않습니다.

`provider: "auto"`인 효과음·환경음·연주곡 요청은 런타임이 직접 만들지 않고 `hub-soundgen`을 쓰라고 알립니다. `instrumental: false`인 노래는 ElevenLabs로 만듭니다. ElevenLabs로 만들려면 `provider: "elevenlabs"`를 적습니다. 배경음악은 [v2.5 요청 예시와 실행 명령](.agents/skills/game-audio/references/runtime.md#elevenlabs-bgm-v25)을 참고하세요. ElevenLabs가 2027년 1월 31일에 `music_v1`, 3월 1일에 `eleven_text_to_sound_v2`를 제거하므로 새 작업에는 쓰지 않습니다.

```powershell
uv sync --locked --python 3.12
uv run --no-sync python -m game_audio.cli doctor
uv run --no-sync python -m game_audio.cli plan .work/request.json
uv run --no-sync python -m game_audio.cli generate .work/request.json --async
```

FFmpeg가 필요합니다. 키는 `.secrets/elevenlabs_api_key`에 키 한 줄만 저장하거나 `ELEVENLABS_API_KEY` 환경변수로 제공합니다. 채팅·요청 JSON·Git에는 넣지 않습니다. `doctor --online`은 생성 없이 계정 상태를 확인합니다. 플러그인 결과는 `import`로 가져올 수 있습니다.

캐릭터 대사와 내레이션은 모두 **Gemini가 기본**이며 `provider: "auto"`로 선택됩니다. 역할(`dialogue_role`)은 용도 기록으로만 남습니다. 이미 채택한 캐릭터의 제공자·모델·목소리는 명시해 유지합니다. [Google AI Studio](https://aistudio.google.com/api-keys)에서 만든 키를 `.secrets/gemini_api_key`에 한 줄로 저장하면 됩니다. `GEMINI_API_KEY` / `GOOGLE_API_KEY` 또는 `GEMINI_API_KEY_FILE`도 지원합니다. `gemini-voices`로 생성 없이 접근을 확인하고, [캐릭터 음성 안내](.agents/skills/game-audio/references/character-voices.md)의 `voice-plan` → `voice-create` → `generate` 흐름으로 사용합니다. 명시한 `only_local`은 Gemini와 Hub를 포함한 모든 원격 생성을 차단합니다. Gemini 키가 없으면 설정이 필요하다고 알리고 다른 제공자로 임의 전환하지 않습니다.

Gemini 대사는 `dialogue_processing: "auto"`가 **밀도 강화**를 적용합니다. 원본 생성 리비전은 보존하며, 작업의 `delivery_revisions`에 후처리 결과를 별도 기록합니다. `none`으로 끄거나, 기존 음원을 [finish-dialogue](.agents/skills/game-audio/references/runtime.md#dialogue-density-finishing)로 보정할 수 있습니다. ElevenLabs에는 자동으로 적용하지 않습니다. 다른 보정은 같은 원본에서 별도 비교하며, 실제 청취 승인과 파일 완성 상태는 구분합니다.

SSH/Linux에서 사용하려면 [설치 안내](.agents/skills/game-audio/references/execution-setup.ko.md)에 따라 **전체 런타임·스킬·FFmpeg**를 설치하고 해당 호스트의 비공개 키 파일을 설정합니다. 스킬 문서 복사만으로 서버 런타임이 갱신되지는 않습니다. Gemini·ElevenLabs API 사용에는 GPU나 로컬 생성 모델이 필요하지 않습니다.

캐릭터의 고정 음색과 대사별 감정 지시를 분리하고, voice ID·만료일·설계문·샘플 WAV·대사 WAV를 보관합니다. 현재 Google 사용자 정의 음성 ID는 1년 뒤 만료되며, 보관한 합성 WAV로 동일 ID/음색을 복원하는 기능은 보장되지 않습니다. 실제 사람 녹음과 동의를 요구하는 Voice Replication을 자동 갱신 수단으로 사용하지 않습니다. 일반 합성은 무료 할당량이 있지만 비공개 대본의 데이터 이용조건과 필요한 유료 API 결제는 해당 프로젝트에서 확인해야 합니다.

플러그인·API 호출 성공과 실제 청취 품질은 각각 확인해야 합니다. Eleven Music의 용도별 이용조건 기록은 생성과 별개로 보관하며, 근거가 없으면 미확인으로 남깁니다. 일반 생성·비교를 막지 않으며 실제 게임 출시 권한으로 자동 승인하지 않습니다.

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

검증:

```powershell
uv run --no-sync ruff check src scripts tests .agents/skills/game-audio/scripts
uv run --no-sync pytest -q
```

Gemini·ElevenLabs 음원 생성은 일시적 HTTP 500·502·503·504·429에 기본 2회 재시도합니다. 같은 작업에 시도 기록과 제한을 남겨 재개해도 무한 반복하지 않습니다. `max_retries: 0`으로 끌 수 있으며, 응답을 잃은 요청은 기존 결과를 먼저 확인합니다. 자세한 내용은 [재시도와 복구](.agents/skills/game-audio/references/retries.md)를 참고하세요.

테스트는 합성 오디오 파일·모의 API를 사용하며 유료 요청을 보내지 않습니다. 실제 Windows 백그라운드 편집 작업도 검사합니다. 이 테스트 결과는 모델의 자연스러운 음질을 입증하지 않습니다.
