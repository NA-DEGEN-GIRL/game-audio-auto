const $ = selector => document.querySelector(selector);
const audio = new Audio(), matched = $("#matched"), status = $("#status");
const BY = { user: "사용자가 정함", agent: "AI가 정함" };
const DECIDED = { trial: "임시로 쓰는 중", accepted: "확정", rejected: "쓰지 않기로 함", unreadable: "결정 기록을 읽지 못함" };
let tracks, current = null, note = "";

function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}
function say(text, error = false) {
  status.textContent = text;
  status.className = error ? "error" : "";
}
function label(button, playing) {
  button.textContent = playing ? `■ ${button.dataset.id}` : `▶ ${button.dataset.id}`;
  button.classList.toggle("on", playing);
}
function stop() {
  audio.pause();
  if (current) label(current, false);
  current = null;
}
function level() {
  const gain = current && tracks.get(current.dataset.id).gain_db;
  audio.volume = matched.checked && gain ? 10 ** (gain / 20) : 1;
}
async function toggle(button) {
  const same = current === button;
  stop();
  say(note);
  if (same) return;
  current = button;
  label(button, true);
  level();
  audio.src = tracks.get(button.dataset.id).original;
  try {
    await audio.play();
  } catch (error) {
    if (error.name === "AbortError" || current !== button) return;  // Another candidate was chosen meanwhile.
    stop();
    say("소리를 재생하지 못했습니다. 에이전트에게 이 페이지를 다시 열어 달라고 해 주세요.", true);
  }
}
function said(text) {  // [tags] are directions; they are not spoken.
  return el("p", "said", ...text.split(/(\[[^\]]*\])/).filter(Boolean).map(part => part.startsWith("[") ? el("span", "tag", part) : part));
}
function decision(design) {
  const { status: state, by, reason } = design.choice || {};
  return `${design.stored} 저장됨` + (DECIDED[state] ? `, ${DECIDED[state]}` : ", 아직 정하지 않음") + (by ? ` (${BY[by]}). 이유: ${reason}` : "");
}
function card(design, spoken) {
  const takes = el("div", "takes", ...design.takes.map(id => {
    const button = el("button", "");
    button.type = "button";
    button.dataset.id = id;
    label(button, false);
    button.addEventListener("click", () => toggle(button));
    return button;
  }));
  const node = el("article", "", el("h3", "", `${design.letter}. ${design.name}`), el("p", "muted", design.description), takes);
  if (design.text && !spoken) takes.before(said(design.text));
  if (design.stored) node.append(el("p", "muted", decision(design)));
  return node;
}

audio.addEventListener("ended", stop);
matched.addEventListener("change", level);
try {
  const response = await fetch("/api/catalog");
  if (!response.ok) throw new Error(response.status);
  const data = await response.json();
  tracks = new Map(data.tracks.map(track => [track.id, track]));
  $("#example").textContent = data.tracks.at(-1).id;
  if (data.tracks.some(track => track.gain_db === null)) {
    matched.checked = false;
    matched.parentElement.hidden = true;
    note = "음량을 재지 못해 원래 크기로 들려줍니다. 큰 소리가 더 좋게 들릴 수 있습니다.";
    say(note);
  }
  for (const { character, designs } of data.cast) {
    // Candidates of one character usually say the same words: show them once.
    const text = designs.every(design => design.text === designs[0].text) ? designs[0].text : null;
    $("main").append(el("section", "", el("h2", "", character), ...(text ? [said(text)] : []), ...designs.map(design => card(design, text))));
  }
} catch {
  say("후보를 불러오지 못했습니다. 에이전트에게 이 페이지를 다시 열어 달라고 해 주세요.", true);
}
