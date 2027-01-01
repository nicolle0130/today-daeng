// 화면은 같은 주소의 /api/ 경로만 부른다. 외부 API 주소와 키는 서버에만 있다.
const form = document.querySelector("#search-form");
const regionSelect = document.querySelector("#region");
const typeSelect = document.querySelector("#type");
const submitButton = document.querySelector("#submit");
const message = document.querySelector("#message");
const notice = document.querySelector("#notice");
const tones = document.querySelector("#tones");
const results = document.querySelector("#results");

const RETRY = "장소 정보를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.";

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text; // 받은 글자를 HTML로 해석하지 않는다
  return element;
}

function fillSelect(select, rows) {
  select.replaceChildren(new Option("선택해 주세요", ""), ...rows.map((row) => new Option(row.name, row.code)));
  select.disabled = false;
}

function fillTones(rows) {
  rows.forEach((row, index) => {
    const label = makeElement("label");
    const radio = makeElement("input");
    radio.type = "radio";
    radio.name = "tone";
    radio.value = row.code;
    radio.checked = index === 0;
    label.append(radio, row.name);
    tones.append(label);
  });
}

function makeCard(item) {
  const card = makeElement("li");
  const noImage = () => makeElement("div", "no-image", "사진이 없어요");
  if (item.image) {
    const image = makeElement("img");
    image.src = item.image;
    image.alt = item.name;
    image.loading = "lazy";
    image.onerror = () => image.replaceWith(noImage());
    card.append(image);
  } else {
    card.append(noImage());
  }
  const place = makeElement("div", "place");
  place.append(makeElement("h2", "", item.name), makeElement("p", "address", item.address));
  if (item.weather) place.append(makeElement("p", "weather", item.weather));
  place.append(makeElement("p", item.reason ? "reason" : "reason missing", item.reason || "추천 이유를 불러오지 못했어요."));
  card.append(place);
  return card;
}

async function loadOptions() {
  try {
    const response = await fetch("/api/options");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    fillSelect(regionSelect, data.regions);
    fillSelect(typeSelect, data.types);
    fillTones(data.tones);
    submitButton.disabled = false;
  } catch {
    showMessage("지역 목록을 불러오지 못했어요. 잠시 뒤 새로고침해 주세요.", true);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const regionName = regionSelect.selectedOptions[0].text;
  const typeName = typeSelect.selectedOptions[0].text;
  const query = new URLSearchParams(new FormData(form));
  query.set("region", regionSelect.value);
  query.set("type", typeSelect.value);

  results.replaceChildren();
  notice.textContent = "";
  submitButton.disabled = true;
  showMessage("불러오는 중이에요. 잠시만 기다려 주세요.");
  try {
    const response = await fetch(`/api/recommend?${query}`);
    const data = await response.json();
    if (!response.ok) {
      showMessage(data.error || RETRY, true);
    } else if (data.items.length === 0) {
      showMessage(`${regionName}에서 ${typeName} 조건에 맞는 장소가 없어요. 다른 조건을 골라 보세요.`);
    } else {
      const found = data.items.some((item) => item.weather) ? "곳과 주변 날씨를" : "곳을";
      showMessage(`${regionName} ${typeName} 반려견 동반 장소 ${data.items.length}${found} 찾았어요.`);
      notice.textContent = data.notice || "";
      results.append(...data.items.map(makeCard));
    }
  } catch {
    showMessage(RETRY, true);
  } finally {
    submitButton.disabled = false;
  }
});

loadOptions();
