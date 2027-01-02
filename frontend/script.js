// 화면은 같은 주소의 /api/ 경로만 부른다. 외부 API 주소와 키는 서버에만 있다.
const form = document.querySelector("#search-form");
const regionSelect = document.querySelector("#region");
const guide = document.querySelector("#guide");
const types = document.querySelector("#types");
const submitButton = document.querySelector("#submit");
const status = document.querySelector("#status");
const message = document.querySelector("#message");
const notice = document.querySelector("#notice");
const tones = document.querySelector("#tones");
const results = document.querySelector("#results");

// 말투마다 맡은 강아지 사진
const GUIDES = { friend: "/images/janggun.webp", guide: "/images/songgun.webp" };
const RETRY = "장소 정보를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.";

// state: idle(처음), loading(기다림), found(찾음), empty(0건), error(실패). 기다릴 때는 발자국이 차례로 나온다.
function showMessage(text, state) {
  message.textContent = text;
  status.className = state;
}

function makeDrawing(id) {
  const drawing = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#${id}`);
  drawing.setAttribute("aria-hidden", "true");
  drawing.append(use);
  return drawing;
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text; // 받은 글자를 HTML로 해석하지 않는다
  return element;
}

function fillRegions(rows) {
  regionSelect.replaceChildren(new Option("선택해 주세요", ""), ...rows.map((row) => new Option(row.name, row.code)));
  regionSelect.disabled = false;
}

// 고르기 단추. 첫 번째를 미리 골라 둔다.
function fillPicks(box, name, drawingPrefix, rows) {
  rows.forEach((row, index) => {
    const label = makeElement("label", `pick ${name}-${row.code}`);
    const radio = makeElement("input");
    radio.type = "radio";
    radio.name = name;
    radio.value = row.code;
    radio.checked = index === 0;
    label.append(radio);
    if (drawingPrefix) label.append(makeDrawing(drawingPrefix + row.code));
    label.append(makeElement("span", "", row.name));
    box.append(label);
  });
}

function weatherDrawing(text) {
  if (text.includes("눈")) return "sky-snow";
  if (/비|소나기/.test(text)) return "sky-rain";
  return text.includes("맑음") ? "sky-sun" : "sky-cloud";
}

function makeCard(item, tone) {
  const card = makeElement("li", `by-${tone}`);
  const noImage = (text) => makeElement("div", "no-image", text);
  if (item.image) {
    const image = makeElement("img");
    image.src = item.image;
    image.alt = item.name;
    image.loading = "lazy";
    image.onerror = () => image.replaceWith(noImage("사진을 불러오지 못했어요"));
    card.append(image);
  } else {
    card.append(noImage("등록된 사진이 없어요"));
  }
  const place = makeElement("div", "place");
  place.append(makeElement("h2", "", item.name), makeElement("p", "address", item.address));
  if (item.weather) {
    const weather = makeElement("p", "weather");
    weather.append(makeDrawing(weatherDrawing(item.weather)), item.weather);
    place.append(weather);
  }
  const reason = item.reason || "추천 이유를 불러오지 못했어요.";
  place.append(makeElement("p", item.reason ? "reason" : "reason missing", reason));
  card.append(place);
  return card;
}

async function loadOptions() {
  try {
    const response = await fetch("/api/options");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    fillRegions(data.regions);
    fillPicks(types, "type", "type-", data.types);
    fillPicks(tones, "tone", "", data.tones);
    submitButton.disabled = false;
  } catch {
    showMessage("지역 목록을 불러오지 못했어요. 잠시 뒤 새로고침해 주세요.", "error");
  }
}

tones.addEventListener("change", (event) => {
  guide.src = GUIDES[event.target.value];
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const regionName = regionSelect.selectedOptions[0].text;
  const typeName = types.querySelector(":checked").closest("label").textContent;
  const query = new URLSearchParams(new FormData(form));

  results.replaceChildren();
  notice.textContent = "";
  submitButton.disabled = true;
  showMessage("불러오는 중이에요. 잠시만 기다려 주세요.", "loading");
  status.scrollIntoView({ behavior: "smooth", block: "center" });
  try {
    const response = await fetch(`/api/recommend?${query}`);
    const data = await response.json();
    if (!response.ok) {
      showMessage(data.error || RETRY, "error");
    } else if (data.items.length === 0) {
      showMessage(`${regionName}에서 ${typeName} 조건에 맞는 장소가 없어요. 다른 조건을 골라 보세요.`, "empty");
    } else {
      const found = data.items.some((item) => item.weather) ? "곳과 주변 날씨를" : "곳을";
      showMessage(`${regionName} ${typeName} 반려견 동반 장소 ${data.items.length}${found} 찾았어요.`, "found");
      notice.textContent = data.notice || "";
      results.append(...data.items.map((item) => makeCard(item, query.get("tone"))));
      status.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  } catch {
    showMessage(RETRY, "error");
  } finally {
    submitButton.disabled = false;
  }
});

loadOptions();
