// Level 4: the web app. It draws the screen and sends typed chat messages to the agent.
//
// `screen` has the same fields as Screen in agent/screen.py. The browser owns it:
// - a manual sort or click changes it here at once,
// - every chat message sends it to the agent, so "pehli wali" means the first card on screen,
// - the agent's reply brings the new screen (after a search, a shortlist change, ...).
// Level 5: the "Talk" button connects to the voice agent through LiveKit (the end of this file).

// Full addresses, so the page works from any local server (port 8000, or VS Code Live Server)
const API_URL = "http://127.0.0.1:8000"; // api/main.py: listing data
const AGENT_URL = "http://127.0.0.1:8001"; // agent/server.py: the chat
const SESSION_ID = crypto.randomUUID(); // a new chat every time the page opens
let room = null; // Level 5: the LiveKit room while voice is on
let agentIdentity = null; // the voice agent in that room, once it has asked for the screen
const NOT_IN_DATA = "Not in our data";

let screen = {
  page: "results",
  results: [], // listing IDs in on-screen order
  sorted_by: "price",
  open_listing: null,
  compare: [],
  shortlist: [],
  history: [],
};

// ---------- Listing data from the API (same server as this page) ----------

const listings = {}; // listing ID -> its data from GET /listings/{id}. A listing never changes.

async function getListing(id) {
  if (!listings[id]) {
    const response = await fetch(`${API_URL}/listings/${id}`);
    if (!response.ok) throw new Error(`Listing ${id}: error ${response.status}`);
    listings[id] = await response.json();
  }
  return listings[id];
}

// ---------- Small helpers ----------

// Data goes into HTML, so characters like < and & must stay plain text
function escape(text) {
  const div = document.createElement("div");
  div.textContent = String(text);
  return div.innerHTML;
}

function lakh(rupees) {
  return `₹${Number((rupees / 100000).toFixed(2))} lakh`; // 220000 -> ₹2.2 lakh
}

function km(value) {
  return `${value.toLocaleString("en-IN")} km`; // 40442 -> 40,442 km
}

function owners(count) {
  const words = ["Unregistered", "First owner", "Second owner", "Third owner"];
  return words[count] ?? `${count} owners`;
}

// ---------- The pages ----------

function shortlistButton(id) {
  return screen.shortlist.includes(id)
    ? `<button data-action="remove" data-id="${id}">Remove from shortlist</button>`
    : `<button data-action="add" data-id="${id}">Add to shortlist</button>`;
}

// One car. place is its number on the results page (#1 is "pehli wali").
function card(car, place) {
  return `
    <div class="card">
      <div class="photo">${place ? `#${place}` : ""} ${escape(car.carmaker)}</div>
      <h3>${escape(car.name)}</h3>
      <p class="price">${lakh(car.listed_price)}</p>
      <p>${car.make_year} · ${km(car.km_driven)} · ${owners(car.owner_count)}</p>
      <p>${escape(car.fuel)} · ${escape(car.transmission)} · ${escape(car.city)}</p>
      <p class="id">Listing ${car.listing_id}</p>
      <button data-action="open" data-id="${car.listing_id}">Details</button>
      ${shortlistButton(car.listing_id)}
    </div>`;
}

async function resultsPage() {
  if (screen.results.length === 0) {
    return `<p class="empty">No listings to show. Ask in the chat, for example
      "Delhi mein 4 lakh tak ki CNG hatchback chahiye".</p>`;
  }
  const cars = await Promise.all(screen.results.map(getListing));
  return `
    <label>Sort by
      <select id="sort">
        <option value="price">Price, cheapest first</option>
        <option value="km">Km driven, lowest first</option>
        <option value="year">Make year, newest first</option>
      </select>
    </label>
    <div class="cards">${cars.map((car, index) => card(car, index + 1)).join("")}</div>`;
}

async function listingPage() {
  if (!screen.open_listing) {
    return `<p class="empty">No listing is open. Click "Details" on a car.</p>`;
  }
  const car = await getListing(screen.open_listing);
  const specs = [
    ["Price", lakh(car.listed_price)],
    ["Make year", car.make_year],
    ["Km driven", km(car.km_driven)],
    ["Owner", owners(car.owner_count)],
    ["Seller", car.seller_type],
    ["City", car.city],
    ["Colour", car.colour],
    ["Body type", car.body_type],
    ["Fuel", car.fuel],
    ["Transmission", car.transmission],
    ["Engine", car.engine_cc && `${car.engine_cc} cc`],
    ["Power", car.power_bhp && `${car.power_bhp} bhp`],
    ["Mileage", car.mileage && `${car.mileage} ${car.mileage_unit}`],
    ["Seats", car.seats],
    ["Boot space", car.boot_space_litres && `${car.boot_space_litres} litres`],
  ];
  const rows = specs.map(([name, value]) => `<tr><th>${name}</th><td>${escape(value ?? NOT_IN_DATA)}</td></tr>`);
  const features = car.all_features.length
    ? `<ul class="features">${car.all_features.map((name) => `<li>${escape(name)}</li>`).join("")}</ul>`
    : `<p class="empty">Our data has no feature list for this car.</p>`;
  return `
    <h2>${escape(car.name)} <span class="id">Listing ${car.listing_id}</span></h2>
    <p>${shortlistButton(car.listing_id)}</p>
    <table>${rows.join("")}</table>
    <h3>Features</h3>
    ${features}`;
}

// How each compare row is named and shown. null means "not in our data".
const COMPARE_ROWS = {
  name: ["Car", (value) => value],
  listed_price: ["Price", lakh],
  make_year: ["Make year", (value) => value],
  km_driven: ["Km driven", km],
  owner_count: ["Owner", owners],
  seller_type: ["Seller", (value) => value],
  fuel: ["Fuel", (value) => value],
  transmission: ["Transmission", (value) => value],
  body_type: ["Body type", (value) => value],
  engine_cc: ["Engine (cc)", (value) => value],
  power_bhp: ["Power (bhp)", (value) => value],
  mileage: ["Mileage", (value) => value],
  mileage_unit: ["Mileage unit", (value) => value],
  seats: ["Seats", (value) => value],
  boot_space_litres: ["Boot space (litres)", (value) => value],
};

async function comparePage() {
  if (screen.compare.length < 2) {
    return `<p class="empty">Nothing to compare yet. Ask in the chat, for example
      "pehli do compare karo".</p>`;
  }
  const query = screen.compare.map((id) => `listing_ids=${id}`).join("&");
  const response = await fetch(`${API_URL}/compare?${query}`);
  if (!response.ok) throw new Error(`Compare: error ${response.status}`);
  const data = await response.json();

  const header = data.listing_ids.map((id) => `<th>Listing ${id}</th>`).join("");
  const rows = data.rows.map((row) => {
    const [name, show] = COMPARE_ROWS[row.field];
    const cells = row.values.map((value) => `<td>${escape(value === null ? NOT_IN_DATA : show(value))}</td>`);
    return `<tr><th>${name}</th>${cells.join("")}</tr>`;
  });
  const onlySome = data.listing_ids.map((id) => {
    const names = data.features_not_in_all[id];
    return `<td>${names.length ? escape(names.join(", ")) : "-"}</td>`;
  });
  return `
    <table class="compare">
      <tr><th></th>${header}</tr>
      ${rows.join("")}
      <tr><th>Features only some list</th>${onlySome.join("")}</tr>
    </table>
    ${data.notes.map((note) => `<p class="note">${escape(note)}</p>`).join("")}`;
}

async function shortlistPage() {
  if (screen.shortlist.length === 0) {
    return `<p class="empty">The shortlist is empty.</p>`;
  }
  const cars = await Promise.all(screen.shortlist.map(getListing));
  return `<div class="cards">${cars.map((car) => card(car)).join("")}</div>`;
}

// The small shortlist box that stays on screen on every page (FR-12)
async function shortlistBox() {
  if (screen.shortlist.length === 0) {
    return `<p class="empty">Say "pehli wali shortlist kar do", or click "Add to shortlist".</p>`;
  }
  const cars = await Promise.all(screen.shortlist.map(getListing));
  return cars
    .map((car) => `
      <div class="saved">
        <button class="link" data-action="open" data-id="${car.listing_id}">
          ${car.listing_id}: ${escape(car.name)}, ${lakh(car.listed_price)}
        </button>
        <button data-action="remove" data-id="${car.listing_id}" title="Remove">×</button>
      </div>`)
    .join("");
}

// ---------- Drawing the screen ----------

const PAGES = { results: resultsPage, listing: listingPage, compare: comparePage, shortlist: shortlistPage };
let renderCount = 0;

async function render() {
  const thisRender = ++renderCount;
  let pageHtml;
  let boxHtml;
  try {
    pageHtml = await PAGES[screen.page]();
    boxHtml = await shortlistBox();
  } catch (error) {
    pageHtml = `<p class="error">Could not load the data: ${escape(error.message)}. Is the API running at ${API_URL}?</p>`;
    boxHtml = "";
  }
  // The data arrives a moment later. If a newer render started meanwhile, this one is old.
  if (thisRender !== renderCount) return;

  document.querySelector("#page").innerHTML = pageHtml;
  document.querySelector("#shortlist").innerHTML = boxHtml;
  for (const tab of document.querySelectorAll("#tabs button")) {
    tab.classList.toggle("active", tab.dataset.page === screen.page);
  }
  const sort = document.querySelector("#sort");
  if (sort) sort.value = screen.sorted_by;
}

// ---------- What the user does by hand ----------

// Shows a page and remembers the page before, so "go back" can return to it.
// The same rule as go_to in agent/screen.py.
function goTo(page) {
  if (page === screen.page) return; // the same page again is no step to go back from
  screen.history.push(screen.page);
  screen.page = page;
}

// One listener for every button, even the ones drawn later
document.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const action = button.dataset.action;
  const id = Number(button.dataset.id);

  if (action === "page") goTo(button.dataset.page);
  if (action === "open") {
    screen.open_listing = id;
    goTo("listing");
  }
  if (action === "add" && !screen.shortlist.includes(id)) screen.shortlist.push(id);
  if (action === "remove") screen.shortlist = screen.shortlist.filter((saved) => saved !== id);
  render();
  sendScreenToAgent();
});

// The value each sort compares. Year is negative, so the newest comes first.
const SORT_VALUE = {
  price: (car) => car.listed_price,
  km: (car) => car.km_driven,
  year: (car) => -car.make_year,
};

// A manual re-sort changes the on-screen order, so "pehli wali" changes too (core check 2)
document.addEventListener("change", (event) => {
  if (event.target.id !== "sort") return;
  const value = SORT_VALUE[event.target.value];
  screen.sorted_by = event.target.value;
  // Ties go by listing ID, as in the API, so the order never jumps
  screen.results = [...screen.results].sort((a, b) => value(listings[a]) - value(listings[b]) || a - b);
  render();
  sendScreenToAgent();
});

// ---------- The chat ----------

function scrollChatToEnd() {
  const messages = document.querySelector("#messages");
  messages.scrollTop = messages.scrollHeight;
}

function addMessage(who, text) {
  const message = document.createElement("div");
  message.className = `message ${who}`;
  message.textContent = text; // plain text, never HTML
  document.querySelector("#messages").append(message);
  scrollChatToEnd();
  return message;
}

document.querySelector("#chat-form").addEventListener("submit", async (event) => {
  event.preventDefault(); // stay on this page
  const input = document.querySelector("#chat-input");
  const text = input.value.trim();
  if (!text) return;

  addMessage("user", text);
  input.value = "";
  if (room) {
    // Voice is on: the voice agent answers, by voice and in the chat, so there is one chat
    await room.localParticipant.sendText(text, { topic: "lk.chat" });
    return;
  }
  input.disabled = true;
  const reply = addMessage("bot", "...");
  const start = performance.now();
  try {
    const response = await fetch(`${AGENT_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: SESSION_ID, text, screen }),
    });
    if (!response.ok) throw new Error(`the agent server answered ${response.status}`);
    const data = await response.json();
    reply.textContent = data.reply;
    const time = document.createElement("small");
    time.textContent = `${((performance.now() - start) / 1000).toFixed(1)} s`;
    reply.append(time);
    screen = data.screen; // the agent's changes: new results, shortlist, page, ...
    render();
  } catch (error) {
    reply.textContent = `Error: ${error.message}. Is the agent server running at ${AGENT_URL}?`;
    reply.classList.add("error");
  }
  scrollChatToEnd(); // the reply is longer than the "..." it replaced
  input.disabled = false;
  input.focus();
});

// ---------- Voice (Level 5): talk to the agent through LiveKit ----------
//
// "Talk" shows the consent note (FR-21). After "I agree", the page gets a LiveKit pass from
// the agent server and joins the room named after this session. The voice agent
// (agent/voice.py) joins it too. Both sides' words come back as text and appear in the chat.

const voiceMessages = {}; // a piece of speech's ID -> its message in the chat

async function startVoice() {
  const response = await fetch(`${AGENT_URL}/voice-token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: SESSION_ID }),
  });
  if (!response.ok) throw new Error(`the agent server answered ${response.status}`);
  const { url, token } = await response.json();

  room = new LivekitClient.Room();
  // The agent's voice: play it as soon as it arrives
  room.on(LivekitClient.RoomEvent.TrackSubscribed, (track) => {
    if (track.kind === "audio") document.body.append(track.attach());
  });
  room.on(LivekitClient.RoomEvent.Disconnected, () => {
    room = null;
    agentIdentity = null;
    showMic();
  });
  room.registerTextStreamHandler("lk.transcription", showVoiceWords);
  // The agent asks for the screen when it joins: the page may show typed results already
  room.registerRpcMethod("get_screen", async (call) => {
    agentIdentity = call.callerIdentity;
    return JSON.stringify(screen);
  });
  // The agent's tools changed the screen: show it at once, not after the reply (FR-12)
  room.registerRpcMethod("show_screen", async (call) => {
    screen = JSON.parse(call.payload);
    render();
    return "ok";
  });
  await room.connect(url, token);
  await room.localParticipant.setMicrophoneEnabled(true);
}

// The browser owns the screen (Level 4), so after a click or sort the voice agent gets it too.
// Then "pehli wali" means the first card on screen, even after a manual re-sort.
function sendScreenToAgent() {
  if (agentIdentity === null) return; // voice is off, or the agent has not joined yet
  room.localParticipant
    .performRpc({ destinationIdentity: agentIdentity, method: "set_screen", payload: JSON.stringify(screen) })
    .catch((error) => console.warn(`The agent did not take the screen: ${error.message}`));
}

// One text stream: the user's words (from Deepgram) or the agent's reply as it is spoken.
// The agent sends both, so the sender does not tell them apart. "lk.transcribed_track_id"
// does: it names the voice the words came from, our mic or the agent's.
async function showVoiceWords(reader) {
  const id = reader.info.attributes["lk.segment_id"];
  const mic = room.localParticipant.getTrackPublication(LivekitClient.Track.Source.Microphone);
  const fromUser = reader.info.attributes["lk.transcribed_track_id"] === mic?.trackSid;
  if (!voiceMessages[id]) voiceMessages[id] = addMessage(fromUser ? "user" : "bot", "");
  const message = voiceMessages[id];
  if (fromUser) {
    message.textContent = await reader.readAll(); // each stream has all the words so far
  } else {
    for await (const piece of reader) {
      message.textContent += piece; // the reply comes in pieces, in time with the voice
      scrollChatToEnd();
    }
  }
  scrollChatToEnd();
}

// The button says what a click will do. Red while the mic is on.
function showMic() {
  const mic = document.querySelector("#mic");
  const micOn = room !== null && room.localParticipant.isMicrophoneEnabled;
  if (room === null) mic.textContent = "Talk";
  else mic.textContent = micOn ? "Mic on: click to mute" : "Mic off: click to talk";
  mic.classList.toggle("on", micOn);
}

document.querySelector("#mic").addEventListener("click", async () => {
  if (room === null) {
    document.querySelector("#consent").showModal(); // the mic waits for "I agree"
    return;
  }
  await room.localParticipant.setMicrophoneEnabled(!room.localParticipant.isMicrophoneEnabled);
  showMic();
});

document.querySelector("#consent").addEventListener("close", async (event) => {
  if (event.target.returnValue !== "agree") return;
  try {
    await startVoice();
  } catch (error) {
    addMessage("bot", `Voice error: ${error.message}. Is the agent server running at ${AGENT_URL}?`)
      .classList.add("error");
    if (room) room.disconnect();
    room = null;
  }
  showMic();
});

addMessage("bot", "नमस्ते! किस city में और कितने budget तक की गाड़ी दिखाऊँ?");
render();
