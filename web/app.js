// The web app (Levels 4-5). It draws the screen, sends typed messages to the agent, and talks
// to the voice agent through LiveKit. The car pictures come from cars.js.
//
// `screen` has the same fields as Screen in agent/screen.py. The browser owns it:
// - a click, sort or page change changes it here at once,
// - every chat message sends it to the agent, so "pehli wali" means the first card on screen,
// - the agent's reply brings the new screen (after a search, a shortlist change, ...).

// The servers run on the computer the page came from. On that computer it is 127.0.0.1; a phone
// on the same Wi-Fi opens the page by the computer's address (such as 192.168.2.129), and
// 127.0.0.1 would be the phone itself. A page opened as a file has no host: then 127.0.0.1.
const HOST = location.hostname || "127.0.0.1";
const API_URL = `http://${HOST}:8000`; // api/main.py: listing data
const AGENT_URL = `http://${HOST}:8001`; // agent/server.py: the chat
const SESSION_ID = newSessionId(); // a new chat every time the page opens
const PAGE_SIZE = 24; // cars on one results page, as in api/search_listings.py
const NOT_IN_DATA = "Not in our data";
let room = null; // Level 5: the LiveKit room while voice is on
let agentIdentity = null; // the voice agent in that room, once it has asked for the screen
let agentState = "initializing"; // what the voice agent says it is doing
let waitingForReply = false; // a typed message is with the agent: send one at a time

let screen = {
  page: "home",
  search: null, // the search behind the results: its limits, sort_by and page_number
  total_found: 0, // how many cars that search found, on all pages
  results: [], // listing IDs on the results page, in on-screen order
  open_listing: null,
  compare: [],
  shortlist: [],
  history: [],
  challan_check: null, // the number on the challans page, such as UP14X8705
};

// A random ID such as 1b4e28ba-2fa1-41d2-883f-0016d3cca427. Browsers give crypto.randomUUID
// only to https pages and to this computer, so a phone on plain http builds it from random bytes.
function newSessionId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
}

// ---------- Icons ----------

// Line icons in a 24 x 24 box, drawn in the text colour (.icon in style.css)
const ICONS = {
  home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
  car: '<path d="M3 13l2.1-5.3A2 2 0 0 1 7 6.4h10a2 2 0 0 1 1.9 1.3L21 13v4h-2M5 17H3v-4h18"/><circle cx="7.5" cy="17" r="2"/><circle cx="16.5" cy="17" r="2"/><path d="M9.5 17h5"/>',
  compare: '<rect x="3" y="4" width="7" height="16" rx="2"/><rect x="14" y="4" width="7" height="16" rx="2"/>',
  heart: '<path d="M12 20s-7.5-4.6-9.3-9.4A5 5 0 0 1 12 6.1a5 5 0 0 1 9.3 4.5C19.5 15.4 12 20 12 20z"/>',
  receipt: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
  shield: '<path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.4 7.5 9.5 4.3-1.1 7.5-4.9 7.5-9.5V6z"/><path d="m9 12 2 2 4-4"/>',
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
  micOff: '<path d="M3 3l18 18M9 9v2a3 3 0 0 0 5.1 2.1M15 10V6a3 3 0 0 0-5.7-1.3M5 11a7 7 0 0 0 11.3 5.5M19 11a7 7 0 0 1-.4 2.3M12 18v3"/>',
  send: '<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>',
  minus: '<path d="M6 12h12"/>',
  close: '<path d="M7 7l10 10M17 7 7 17"/>',
  phoneOff: '<path d="M3.6 14.6c4.6-3.8 12.2-3.8 16.8 0l-1.9 2.6-3.6-1.3v-2.5a11 11 0 0 0-5.8 0v2.5l-3.6 1.3z"/>',
  left: '<path d="M15 6l-6 6 6 6"/>',
  right: '<path d="M9 6l6 6-6 6"/>',
  back: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
  pin: '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  sparkle: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/>',
  sort: '<path d="M7 4v16M4 7l3-3 3 3M17 20V4M14 17l3 3 3-3"/>',
  calendar: '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 9.5h17M8 3v4M16 3v4"/>',
  gauge: '<path d="M4.6 17.5a8.5 8.5 0 1 1 14.8 0"/><path d="M12 13.5l3.6-3.6"/><circle cx="12" cy="13.5" r="1.3"/>',
  user: '<circle cx="12" cy="8" r="3.6"/><path d="M5 20c.8-3.6 3.6-5.6 7-5.6s6.2 2 7 5.6"/>',
  fuel: '<path d="M5 20V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v15M3.5 20h13M8 7.5h4M15 9h2a2 2 0 0 1 2 2v5a1.5 1.5 0 0 0 3 0V8l-3-3"/>',
  gear: '<circle cx="6" cy="5.5" r="1.8"/><circle cx="12" cy="5.5" r="1.8"/><circle cx="18" cy="5.5" r="1.8"/><circle cx="6" cy="18.5" r="1.8"/><circle cx="12" cy="18.5" r="1.8"/><path d="M6 7.3v9.4M12 7.3v9.4M18 7.3V12H6"/>',
  store: '<path d="M4 10v9.5h16V10M3 5.5 5 3h14l2 2.5V8a2.7 2.7 0 0 1-5.4 0 2.7 2.7 0 0 1-5.3 0A2.7 2.7 0 0 1 3 8z"/><path d="M10 19.5V15h4v4.5"/>',
};

function icon(name) {
  return `<span class="icon" aria-hidden="true"><svg viewBox="0 0 24 24">${ICONS[name]}</svg></span>`;
}

// ---------- Listing data from the API ----------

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

// Data goes into HTML, so characters like < & and " must stay plain text
function escape(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function lakh(rupees) {
  if (rupees >= 10000000) return `₹${Number((rupees / 10000000).toFixed(2))} crore`;
  if (rupees < 100000) return `₹${rupees.toLocaleString("en-IN")}`; // 60000 -> ₹60,000
  return `₹${Number((rupees / 100000).toFixed(2))} lakh`; // 220000 -> ₹2.2 lakh
}

function km(value) {
  return `${value.toLocaleString("en-IN")} km`; // 40442 -> 40,442 km
}

function owners(count) {
  const words = ["Unregistered", "1st owner", "2nd owner", "3rd owner"];
  return words[count] ?? `${count}th owner`;
}

function capitalize(text) {
  return text.charAt(0).toUpperCase() + text.slice(1); // "dealer" -> "Dealer"
}

// ---------- The pages ----------

// Example requests. A click sends them like typed words.
const EXAMPLES = [
  "Delhi mein 4 lakh tak ki CNG hatchback chahiye",
  "Noida mein Swift, 5 lakh tak",
  "Gurgaon mein 10 lakh tak ki automatic SUV",
];

// The orders search_listings knows, as the sort menu names them
const SORTS = {
  price: "Price: low to high",
  price_high: "Price: high to low",
  km: "Km driven: lowest first",
  year: "Make year: newest first",
};

// The four demo cities. A browse from the home page searches all of them.
// (LUXURY_MAKERS comes from cars.js, which gives those cars classic paints.)
const CITIES = ["New Delhi", "Noida", "Gurgaon", "Ghaziabad"];

// Searches the home page starts by hand, without the agent, in all four cities
const BROWSE = {
  Hatchback: { body_type: ["Hatchback"] },
  Sedan: { body_type: ["Sedan"] },
  SUV: { body_type: ["SUV"] },
  MUV: { body_type: ["MUV"] },
  Van: { body_type: ["Minivans"] },
  Luxury: { carmaker: LUXURY_MAKERS, sort_by: "price_high" },
};

// The body type tiles on the home page: the browse name, a line about it, and its paint
const BODY_TILES = [
  ["Hatchback", "Small and easy to park", "yellow"],
  ["Sedan", "A boot and a smooth ride", "teal"],
  ["SUV", "Sits high, takes rough roads", "blue"],
  ["MUV", "Seven seats for the family", "green"],
  ["Van", "Room for everything", "coral"],
];

// The carmakers in our demo listings (data/README.md: the demo subset), for the moving strip
const CARMAKERS = [
  "Maruti", "Hyundai", "Honda", "Mahindra", "Tata", "Mercedes-Benz", "Skoda", "Chevrolet",
  "Renault", "Volkswagen", "Kia", "Toyota", "Ford", "BMW", "Nissan", "Audi", "Jaguar", "MG",
  "Mini", "Bentley", "Porsche", "Datsun", "Fiat", "Volvo",
];

function pageHead(eyebrow, title, right = "") {
  return `
    <header class="page-head">
      <div>
        <p class="eyebrow">${eyebrow}</p>
        <h1>${title}</h1>
      </div>
      ${right}
    </header>`;
}

// Words to say, as buttons. A click sends them like a typed message.
function askChips(texts) {
  return texts
    .map((text) => `<button class="chip" data-action="ask" data-text="${escape(text)}">${escape(text)}</button>`)
    .join("");
}

// A page with nothing to show yet, and what to say instead
function emptyBox(title, text, chips = []) {
  return `
    <section class="empty">
      ${carArt({ body_type: "Hatchback", model: "" }, "", "violet")}
      <h2>${title}</h2>
      <p>${text}</p>
      <div class="chips">${askChips(chips)}</div>
    </section>`;
}

// Saves or unsaves a car (FR-12). The heart is filled when the car is on the shortlist.
function heartButton(id) {
  const saved = screen.shortlist.includes(id);
  return `
    <button class="heart ${saved ? "on" : ""}" data-action="${saved ? "remove" : "add"}"
            data-id="${id}" title="${saved ? "Remove from shortlist" : "Add to shortlist"}">
      ${icon("heart")}
    </button>`;
}

// One car. place is its number on the results page (#1 is "pehli wali").
function card(car, place) {
  return `
    <article class="card">
      <button class="card-picture" data-action="open" data-id="${car.listing_id}"
              aria-label="Open listing ${car.listing_id}">
        ${carArt(car)}
        ${place ? `<span class="place">#${place}</span>` : ""}
      </button>
      ${heartButton(car.listing_id)}
      <div class="card-body">
        <h3><button data-action="open" data-id="${car.listing_id}">${escape(car.model)}</button></h3>
        <p class="variant">${escape(car.variant)} · Listing ${car.listing_id}</p>
        <p class="price">${lakh(car.listed_price)}</p>
        <ul class="specs">
          <li>${icon("calendar")}${car.make_year}</li>
          <li>${icon("gauge")}${km(car.km_driven)}</li>
          <li>${icon("user")}${owners(car.owner_count)}</li>
          <li>${icon("store")}${escape(capitalize(car.seller_type))}</li>
          <li>${icon("fuel")}${escape(car.fuel)}</li>
          <li>${icon("gear")}${escape(car.transmission)}</li>
        </ul>
        <p class="where">${icon("pin")} ${escape(car.city)}</p>
      </div>
    </article>`;
}

// The search's limits as chips, so the user sees what was searched
function searchChips(search) {
  const chips = search.city.length === CITIES.length ? ["All of Delhi NCR"] : [...search.city];
  if (search.max_price) chips.push(`Up to ${lakh(search.max_price)}`);
  chips.push(...(search.body_type ?? []), ...(search.fuel ?? []));
  if (search.transmission) chips.push(search.transmission);
  if (search.min_year) chips.push(`${search.min_year} or newer`);
  if (search.max_km) chips.push(`Up to ${km(search.max_km)}`);
  if (search.max_owners === 1) chips.push("1st owner only");
  if (search.max_owners > 1) chips.push(`Up to ${search.max_owners} owners`);
  chips.push(...(search.carmaker ?? []), ...(search.model ?? []), ...(search.features ?? []));
  return chips.map((chip) => `<span class="chip quiet">${escape(chip)}</span>`).join("");
}

// Previous and next, when the search found more than one page
function pager() {
  const number = screen.search.page_number;
  const pages = Math.ceil(screen.total_found / PAGE_SIZE);
  if (pages <= 1) return "";
  const first = (number - 1) * PAGE_SIZE + 1;
  const last = first + screen.results.length - 1;
  return `
    <nav class="pager" aria-label="Result pages">
      <button class="button" data-action="turn-page" data-number="${number - 1}"
              ${number <= 1 ? "disabled" : ""}>${icon("left")} Previous</button>
      <span>Cars ${first}–${last} of ${screen.total_found} · Page ${number} of ${pages}</span>
      <button class="button" data-action="turn-page" data-number="${number + 1}"
              ${number >= pages ? "disabled" : ""}>Next ${icon("right")}</button>
    </nav>`;
}

// The home page's counts and luxury cars, asked from the API once
let homeData = null;

async function loadHomeData() {
  if (homeData) return homeData;
  const counts = {};
  let luxuryIds = [];
  for (const [name, search] of Object.entries(BROWSE)) {
    const found = await findCars({ city: CITIES, ...search });
    counts[name] = found.total_found;
    if (name === "Luxury") luxuryIds = found.listings.slice(0, 4).map((car) => car.listing_id);
  }
  homeData = { counts, luxury: await Promise.all(luxuryIds.map(getListing)) };
  return homeData;
}

// The demo story, as the chat goes (core check 1). The facts are listing 777's.
const SAMPLE_CHAT = [
  ["user", "Delhi mein 4 lakh tak ki CNG hatchback chahiye, 70 hazaar km tak"],
  ["bot", "5 cars मिलीं। सबसे सस्ती listing 777 है, Maruti Alto 800 CNG, ₹2.2 लाख की।"],
  ["user", "Pehli wali kitne saal purani hai?"],
  ["bot", "Listing 777 2014 की है, और first owner की है।"],
  ["user", "Theek hai, Saturday ko dekhne jaana hai."],
  ["bot", "Listing 777, New Delhi, इस Saturday। Demo request save कर दूँ?"],
];

async function homePage() {
  const { counts, luxury } = await loadHomeData();
  const tiles = BODY_TILES.map(([name, line, paint]) => `
    <button class="type-tile" data-action="browse" data-name="${name}">
      ${carArt({ body_type: BROWSE[name].body_type[0], model: "" }, "", paint)}
      <span class="type-name">${name}</span>
      <span class="type-line">${line}</span>
      <span class="type-count">${counts[name]} cars ${icon("right")}</span>
    </button>`);
  const makers = CARMAKERS.map((name) => `<span>${name}</span>`).join("");
  const chat = SAMPLE_CHAT.map(([who, text]) => `<div class="message ${who}">${text}</div>`);

  return `
    <section class="hero">
      <div class="hero-glow" aria-hidden="true"></div>
      <div class="container hero-inner">
        <p class="hero-label"><span class="live-dot"></span> Voice assistant · Hindi · English · Hinglish</p>
        <h1>Budget batao<br><em>gaadi chuno</em></h1>
        <p class="lead">Say what you want, the way you would tell a friend. Used cars in Delhi
          NCR, and every answer comes from the listing data.</p>
        <div class="hero-actions">
          <button class="button primary big" data-action="talk">${icon("mic")} Talk to the assistant</button>
          <a class="button big" href="#browse">Browse the cars ${icon("right")}</a>
        </div>
        <div class="chips">${askChips(EXAMPLES)}</div>
        <div class="showroom" aria-hidden="true">
          <p class="float-card said">${icon("mic")} "Delhi mein 4 lakh tak ki CNG hatchback chahiye"</p>
          <div class="lineup">
            ${carArt({ body_type: "Hatchback", model: "" }, "", "yellow")}
            ${carArt({ body_type: "SUV", model: "" }, "", "blue")}
            ${carArt({ body_type: "Sedan", model: "" }, "", "green")}
          </div>
          <p class="float-card replied"><span class="orb"></span> 5 cars मिलीं। सबसे सस्ती listing 777 है।</p>
        </div>
      </div>
    </section>

    <section class="strip">
      <div class="container stats">
        <p><strong>500</strong> sample listings</p>
        <p><strong>4</strong> cities in Delhi NCR</p>
        <p><strong>117</strong> car models</p>
        <p><strong>3</strong> languages to talk in</p>
      </div>
      <div class="marquee" aria-label="Carmakers in our listings">
        <div class="marquee-track">${makers}${makers}</div>
      </div>
    </section>

    <section class="section" id="browse">
      <div class="container">
        <header class="section-head">
          <p class="kicker">Browse</p>
          <h2>Pick a <em>shape</em></h2>
          <p class="section-lead">Every car of that kind in our four cities, cheapest first.
            Sort it, or ask the assistant to narrow it down.</p>
        </header>
        <div class="type-tiles">${tiles.join("")}</div>
      </div>
    </section>

    <section class="section soft">
      <div class="container talk-grid">
        <div>
          <p class="kicker">How it works</p>
          <h2>Talk the way <em>you talk</em></h2>
          <p class="section-lead">No forms to fill. Say it in Hindi, English or both, and the
            screen follows the chat.</p>
          <ol class="steps">
            <li><span>01</span><div><h3>Bolo</h3><p>Say a city and a budget, and anything else
              that matters: fuel, km, owners, a carmaker.</p></div></li>
            <li><span>02</span><div><h3>Dekho</h3><p>The cars appear as numbered cards, so
              "pehli wali" always means the first card on screen.</p></div></li>
            <li><span>03</span><div><h3>Chuno</h3><p>Compare two or three, save the ones you
              like, and ask for a demo visit.</p></div></li>
          </ol>
        </div>
        <div class="sample-chat">
          <p class="sample-head"><span class="orb"></span> A chat from the demo</p>
          <div class="sample-messages">${chat.join("")}</div>
          <button class="button primary" data-action="ask" data-text="${escape(SAMPLE_CHAT[0][1])}">
            ${icon("sparkle")} Try this chat
          </button>
        </div>
      </div>
    </section>

    <section class="section dark">
      <div class="container">
        <header class="section-head split">
          <div>
            <p class="kicker">The luxury shelf</p>
            <h2>Something <em>special</em></h2>
            <p class="section-lead">${counts.Luxury} cars from Mercedes-Benz, BMW, Audi, Jaguar,
              Porsche, Bentley, Volvo and Mini, the most expensive first.</p>
          </div>
          <button class="button light" data-action="browse" data-name="Luxury">
            See all ${counts.Luxury} ${icon("right")}
          </button>
        </header>
        <div class="cards shelf">${luxury.map((car) => card(car)).join("")}</div>
      </div>
    </section>

    <section class="section">
      <div class="container service-grid">
        <div class="service-card">
          <span class="service-icon">${icon("receipt")}</span>
          <div>
            <p class="kicker">Now live</p>
            <h2>Challan check, <em>by voice</em></h2>
            <p class="section-lead">Say a vehicle, licence or challan number, and hear its
              challans and what is left to pay. Demo data.</p>
          </div>
          <div class="actions">
            <button class="button primary" data-action="page" data-page="challans">
              Check challans ${icon("right")}
            </button>
            <button class="button" data-action="ask" data-text="UP14X8705 ke challan batao">
              Try UP14X8705
            </button>
          </div>
        </div>
        <div class="service-card upcoming">
          <span class="service-icon">${icon("shield")}</span>
          <div>
            <p class="kicker">Coming later <span class="soon">Soon</span></p>
            <h2>Car insurance, <em>by voice</em></h2>
            <p class="section-lead">Ask about insurance for the car you pick, in the same
              chat.</p>
          </div>
        </div>
      </div>
    </section>`;
}

async function resultsPage() {
  if (!screen.search) {
    return pageHead("Cars", "What are you looking for?") +
      emptyBox("No search yet", "Say or type a city and a budget, for example:", EXAMPLES);
  }
  const found = screen.total_found;
  const options = Object.entries(SORTS)
    .map(([value, words]) => `<option value="${value}">${words}</option>`)
    .join("");
  const sort = `<label class="sort">${icon("sort")}<select id="sort" aria-label="Sort by">${options}</select></label>`;
  const head = pageHead("Results", found === 1 ? "1 car found" : `${found} cars found`, sort);
  const chips = `<div class="chips search-chips">${searchChips(screen.search)}</div>`;
  if (screen.results.length === 0) {
    const text = found ? "This page is past the last car." : "Try a higher budget or a nearby city.";
    const tries = found ? [] : ["Budget thoda badha do", "Noida mein bhi dikhao"];
    return head + chips + emptyBox(found ? "No cars on this page" : "No cars match", text, tries);
  }
  const cars = await Promise.all(screen.results.map(getListing));
  return `
    ${head}${chips}
    <div class="cards">${cars.map((car, index) => card(car, index + 1)).join("")}</div>
    ${pager()}`;
}

async function listingPage() {
  if (!screen.open_listing) {
    return pageHead("Listing", "No car is open") +
      emptyBox("No car is open", 'Open a car from the results, or say "pehli wali dikhao".');
  }
  const car = await getListing(screen.open_listing);
  const saved = screen.shortlist.includes(car.listing_id);
  const facts = [
    ["Make year", car.make_year],
    ["Km driven", km(car.km_driven)],
    ["Owner", owners(car.owner_count)],
    ["Fuel", car.fuel],
    ["Gearbox", car.transmission],
    ["Seller", capitalize(car.seller_type)],
  ];
  // null means "not in our data", and the page says so
  const specs = [
    ["Body type", car.body_type],
    ["Colour", car.colour],
    ["Engine", car.engine_cc && `${car.engine_cc} cc`],
    ["Power", car.power_bhp && `${car.power_bhp} bhp`],
    ["Torque", car.torque_nm && `${car.torque_nm} Nm`],
    ["Mileage", car.mileage && `${car.mileage} ${car.mileage_unit}`],
    ["Seats", car.seats],
    ["Boot space", car.boot_space_litres && `${car.boot_space_litres} litres`],
    ["Ground clearance", car.ground_clearance_mm && `${car.ground_clearance_mm} mm`],
    ["Top speed", car.top_speed_kmph && `${car.top_speed_kmph} km/h`],
    ["0 to 100 km/h", car.acceleration_seconds && `${car.acceleration_seconds} s`],
  ];
  const back = screen.history.length
    ? `<button class="back" data-action="back">${icon("back")} Back</button>`
    : "";
  const features = car.all_features.length
    ? `<ul class="features">${car.all_features.map((name) => `<li>${icon("check")}${escape(name)}</li>`).join("")}</ul>`
    : `<p class="muted">Our data has no feature list for this car.</p>`;
  return `
    ${back}
    <section class="detail">
      <div class="detail-picture">
        ${carArt(car, "large")}
        ${heartButton(car.listing_id)}
        <p class="art-note">A drawing of a ${escape(car.body_type.toLowerCase())}, not a photo of this car</p>
      </div>
      <div class="detail-info">
        <p class="eyebrow">Listing ${car.listing_id} · ${icon("pin")} ${escape(car.city)}</p>
        <h1>${escape(car.model)}</h1>
        <p class="variant">${escape(car.variant)}</p>
        <p class="price big">${lakh(car.listed_price)}</p>
        <ul class="facts">
          ${facts.map(([name, value]) => `<li><span>${name}</span><strong>${escape(value)}</strong></li>`).join("")}
        </ul>
        <div class="actions">
          <button class="button primary" data-action="${saved ? "remove" : "add"}" data-id="${car.listing_id}">
            ${icon("heart")} ${saved ? "Remove from shortlist" : "Add to shortlist"}
          </button>
          <button class="button" data-action="ask" data-text="Yeh wali dekhne jaana hai">
            Ask for a visit
          </button>
        </div>
      </div>
    </section>
    <section class="panel">
      <h2>Specifications</h2>
      <dl class="spec-grid">
        ${specs.map(([name, value]) => `<div><dt>${name}</dt><dd>${escape(value ?? NOT_IN_DATA)}</dd></div>`).join("")}
      </dl>
    </section>
    <section class="panel">
      <h2>Features <span class="muted">${car.all_features.length} in our data</span></h2>
      ${features}
    </section>`;
}

// How each compare row is named and shown. null means "not in our data".
const COMPARE_ROWS = {
  listed_price: ["Price", lakh],
  make_year: ["Make year", (value) => value],
  km_driven: ["Km driven", km],
  owner_count: ["Owner", owners],
  seller_type: ["Seller", capitalize],
  fuel: ["Fuel", (value) => value],
  transmission: ["Gearbox", (value) => value],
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
    return pageHead("Compare", "Side by side") +
      emptyBox("Nothing to compare yet", "After a search, say which cars to compare.", [
        "Pehli do compare karo",
      ]);
  }
  const query = screen.compare.map((id) => `listing_ids=${id}`).join("&");
  const response = await fetch(`${API_URL}/compare?${query}`);
  if (!response.ok) throw new Error(`Compare: error ${response.status}`);
  const data = await response.json();
  const cars = await Promise.all(data.listing_ids.map(getListing));

  const heads = cars.map((car) => `
    <th>
      <button class="compare-car" data-action="open" data-id="${car.listing_id}">
        ${carArt(car)}
        <strong>${escape(car.model)}</strong>
        <small>${escape(car.variant)} · Listing ${car.listing_id}</small>
      </button>
    </th>`);
  // The car's name is in the header, so the rows start with the price
  const rows = data.rows
    .filter((row) => COMPARE_ROWS[row.field])
    .map((row) => {
      const [name, show] = COMPARE_ROWS[row.field];
      const cells = row.values.map((value) => `<td>${escape(value === null ? NOT_IN_DATA : show(value))}</td>`);
      return `<tr><th>${name}</th>${cells.join("")}</tr>`;
    });
  const onlySome = data.listing_ids.map((id) => {
    const names = data.features_not_in_all[id];
    const chips = names.map((name) => `<span class="chip quiet">${escape(name)}</span>`).join("");
    return `<td>${names.length ? chips : "-"}</td>`;
  });
  return `
    ${pageHead("Compare", `${cars.length} cars side by side`)}
    <div class="compare-wrap">
      <table class="compare">
        <thead><tr><th></th>${heads.join("")}</tr></thead>
        <tbody>
          ${rows.join("")}
          <tr><th>Features only some list</th>${onlySome.join("")}</tr>
        </tbody>
      </table>
    </div>
    ${data.notes.map((note) => `<p class="note">${icon("sparkle")} ${escape(note)}</p>`).join("")}`;
}

async function shortlistPage() {
  const count = screen.shortlist.length;
  const title = count === 1 ? "1 saved car" : `${count} saved cars`;
  const head = pageHead("Shortlist", count ? title : "Your shortlist");
  if (count === 0) {
    return head + emptyBox("No saved cars yet", 'Tap the heart on a car, or say "pehli wali shortlist kar do".');
  }
  const cars = await Promise.all(screen.shortlist.map(getListing));
  return `${head}<div class="cards">${cars.map((car) => card(car)).join("")}</div>`;
}

// The shortlist in the header, on every page (FR-12): the newest 3 saved cars and the count
async function savedPill() {
  if (screen.shortlist.length === 0) return `${icon("heart")} Shortlist`;
  const cars = await Promise.all(screen.shortlist.slice(-3).map(getListing));
  const pictures = cars.map((car) => carArt(car, "tiny")).join("");
  return `<span class="saved-pictures">${pictures}</span>${icon("heart")} ${screen.shortlist.length}`;
}

// ---------- The challan check ----------

const challanResults = {}; // number -> its reply from POST /challans. Demo data never changes.

// The challans for one number. POST, so the number is never in an address or a server log.
// Throws with the API's reason, such as "'UP' is not a vehicle, licence or challan number".
async function getChallans(number) {
  if (challanResults[number]) return challanResults[number];
  const response = await fetch(`${API_URL}/challans`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ number }),
  });
  const data = await response.json();
  if (!response.ok) {
    const reason = typeof data.detail === "string" ? data.detail : "Type a vehicle, licence or challan number.";
    throw new Error(reason);
  }
  challanResults[data.number] = data; // under the cleaned number, as the screen keeps it
  return data;
}

// "2026-10-18" -> "18 Oct 2026". "T00:00" reads it as a local date, so the day never shifts.
function shortDate(isoDate) {
  return new Date(`${isoDate}T00:00`).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function challanCard(challan) {
  const status = challan.status === "pending" ? "Pending" : "Paid";
  return `
    <article class="challan">
      <div>
        <h3>${escape(challan.offence)}</h3>
        <p class="challan-meta">${shortDate(challan.challan_date)} · ${icon("pin")} ${escape(challan.place)}</p>
        <p class="challan-meta">Challan ${escape(challan.challan_number)}</p>
      </div>
      <div class="challan-fine">
        <strong>${lakh(challan.fine_rupees)}</strong>
        <span class="status ${challan.status}">${status}</span>
      </div>
    </article>`;
}

async function challansPage() {
  const head = pageHead(`${icon("receipt")} Challan check · demo data`, "Traffic challans");
  // The page's own lookup: the API answers, no LLM needed (like a sort by hand)
  const form = `
    <form id="challan-form" class="challan-form" autocomplete="off">
      <input name="number" maxlength="40" required aria-label="Vehicle, licence or challan number"
             placeholder="Vehicle, licence or challan no.">
      <button class="button primary" type="submit">Check</button>
    </form>
    <p id="challan-error" class="form-error" role="alert"></p>
    <p class="note">${icon("sparkle")} Demo data: the challans are made up. The number is never
      saved. Real challans are checked and paid on the official e-challan website.</p>`;
  if (!screen.challan_check) {
    return head + form + emptyBox(
      "Check a vehicle's challans",
      "Type a vehicle, licence or challan number above, or ask the assistant.",
      ["UP14X8705 ke challan batao"],
    );
  }

  const result = await getChallans(screen.challan_check);
  if (result.found === 0) {
    return head + form + emptyBox(
      "No challans found",
      `Our demo data has no challan for ${escape(result.number)}. Check the number.`,
      ["UP14X8705 ke challan batao"],
    );
  }
  // A licence number is shown only by its last 4 characters, as the agent says it
  const number = result.matched_by === "licence number"
    ? `licence number ending ${escape(result.number.slice(-4))}`
    : `${result.matched_by} ${escape(result.number)}`;
  const count = result.found === 1 ? "1 challan" : `${result.found} challans`;
  const toPay = result.pending_rupees ? `${lakh(result.pending_rupees)} to pay` : "nothing to pay";
  return `
    ${head}${form}
    <section class="panel challan-summary">
      <p class="eyebrow">For ${number}</p>
      <h2>${count}, <em>${toPay}</em></h2>
    </section>
    <div class="challan-list">${result.challans.map(challanCard).join("")}</div>`;
}

// ---------- Drawing the screen ----------

const PAGES = {
  home: homePage,
  results: resultsPage,
  listing: listingPage,
  compare: comparePage,
  shortlist: shortlistPage,
  challans: challansPage,
};
let renderCount = 0;
let shownPage = null; // the page on screen now, to scroll to the top when it changes

async function render() {
  const thisRender = ++renderCount;
  let pageHtml;
  let pillHtml;
  let fullWidth = screen.page === "home"; // the home page runs edge to edge
  try {
    pageHtml = await PAGES[screen.page]();
    pillHtml = await savedPill();
  } catch (error) {
    pageHtml = `<p class="error">Could not load the data: ${escape(error.message)}. Is the API running at ${API_URL}?</p>`;
    pillHtml = `${icon("heart")} Shortlist`;
    fullWidth = false;
  }
  // The data arrives a moment later. If a newer render started meanwhile, this one is old.
  if (thisRender !== renderCount) return;

  // Every page but home sits in the middle column
  document.querySelector("#page").innerHTML = fullWidth
    ? pageHtml
    : `<div class="container page-body">${pageHtml}</div>`;
  const pill = document.querySelector("#saved-pill");
  pill.innerHTML = pillHtml;
  pill.classList.toggle("active", screen.page === "shortlist");
  // The listing page has no menu link of its own: it belongs to the cars
  const menuPage = screen.page === "listing" ? "results" : screen.page;
  for (const item of document.querySelectorAll("#menu [data-page]")) {
    item.classList.toggle("active", item.dataset.page === menuPage);
  }
  document.querySelector("#results-count").textContent = screen.search ? screen.total_found : "";
  const sort = document.querySelector("#sort");
  if (sort) sort.value = screen.search.sort_by;
  showSuggestions();
  if (screen.page !== shownPage) window.scrollTo({ top: 0 });
  shownPage = screen.page;
}

// Chips over the chat box: what the user can say on this page
function suggestions() {
  if (screen.page === "results" && screen.results.length) {
    const words = ["Pehli wali dikhao", "Pehli do compare karo"];
    if (screen.search.sort_by !== "km") words.push("Kam chali hui pehle dikhao");
    if (screen.search.page_number * PAGE_SIZE < screen.total_found) words.push("Aur dikhao");
    return words;
  }
  if (screen.page === "listing" && screen.open_listing) {
    return ["AC hai?", "Mileage kitna hai?", "Shortlist kar do", "Yeh wali dekhne jaana hai"];
  }
  if (screen.page === "compare" && screen.compare.length) {
    return ["Kaunsi zyada nayi hai?", "Wapas jao"];
  }
  if (screen.page === "shortlist" && screen.shortlist.length) return ["Results dikhao", "Wapas jao"];
  if (screen.page === "challans") {
    if (!screen.challan_check) return ["UP14X8705 ke challan batao"];
    return ["Kitna bharna baaki hai?", "Challan kaise bharun?", "Wapas jao"];
  }
  return EXAMPLES;
}

function showSuggestions() {
  document.querySelector("#suggestions").innerHTML = askChips(suggestions());
}

// ---------- What the user does by hand ----------

// Shows a page and remembers the page before, so "go back" can return to it.
// The same rule as go_to in agent/screen.py.
function goTo(page) {
  if (page === screen.page) return; // the same page again is no step to go back from
  screen.history.push(screen.page);
  screen.page = page;
}

// One page of cars from the API. search has search_listings' fields: a list goes as
// name=a&name=b, and a limit that is missing or null is left out. Throws if the API fails.
async function findCars(search) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(search)) {
    if (value === null || value === undefined) continue;
    for (const one of [value].flat()) params.append(name, one);
  }
  const response = await fetch(`${API_URL}/listings?${params}`);
  if (!response.ok) throw new Error(`the API answered ${response.status}`);
  return response.json();
}

// Puts a search's cars on the results page. The browser owns the screen, so it may search by
// itself: a browse from the home page, a manual sort or a page change.
async function showSearch(search) {
  const found = await findCars(search);
  screen.search = { sort_by: "price", page_number: 1, ...search };
  screen.total_found = found.total_found;
  screen.results = found.listings.map((car) => car.listing_id);
}

// A manual sort or page change runs the search again in the API, so it covers every car
// found, not only the 24 on screen
async function searchAgain(changes) {
  await showSearch({ ...screen.search, ...changes });
}

// One listener for every button, even the ones drawn later
document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const action = button.dataset.action;
  const id = Number(button.dataset.id);

  // These two use the chat, not the screen
  if (action === "ask") return sendMessage(button.dataset.text);
  if (action === "talk") return talk();

  if (action === "page") goTo(button.dataset.page);
  if (action === "browse") {
    try {
      await showSearch({ city: CITIES, ...BROWSE[button.dataset.name] });
    } catch (error) {
      return showError(`Could not load the cars: ${error.message}. Is the API running?`);
    }
    goTo("results");
  }
  if (action === "open") {
    screen.open_listing = id;
    goTo("listing");
  }
  if (action === "add" && !screen.shortlist.includes(id)) screen.shortlist.push(id);
  if (action === "remove") screen.shortlist = screen.shortlist.filter((saved) => saved !== id);
  if (action === "back" && screen.history.length) screen.page = screen.history.pop();
  if (action === "turn-page") {
    try {
      await searchAgain({ page_number: Number(button.dataset.number) });
    } catch (error) {
      return showError(`Could not load that page: ${error.message}. Is the API running?`);
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  render();
  sendScreenToAgent();
});

// A manual sort changes the on-screen order, so "pehli wali" changes too (core check 2)
document.addEventListener("change", async (event) => {
  if (event.target.id !== "sort") return;
  try {
    await searchAgain({ sort_by: event.target.value, page_number: 1 });
  } catch (error) {
    return showError(`Could not sort: ${error.message}. Is the API running?`);
  }
  render();
  sendScreenToAgent();
});

// A challan check typed on the challans page. The agent sees it in its next screen note.
document.addEventListener("submit", async (event) => {
  if (event.target.id !== "challan-form") return;
  event.preventDefault(); // stay on this page
  try {
    const result = await getChallans(event.target.elements.number.value);
    screen.challan_check = result.number;
  } catch (error) {
    document.querySelector("#challan-error").textContent = error.message;
    return;
  }
  render();
  sendScreenToAgent();
});

// ---------- The chat ----------

// The chat starts folded, so the home page runs edge to edge
function openAssistant(focus = false) {
  document.body.classList.add("assistant-open");
  scrollChatToEnd();
  if (focus) document.querySelector("#chat-input").focus();
}

function closeAssistant() {
  document.body.classList.remove("assistant-open");
}

document.querySelector("#assistant-open").addEventListener("click", () => openAssistant(true));
document.querySelector("#assistant-close").addEventListener("click", closeAssistant);

// What the assistant is doing: the orb moves with it, and the words say it
const STATES = {
  idle: "Type or talk · Hindi, English, Hinglish",
  connecting: "Connecting the voice…",
  listening: "Listening…",
  muted: "Mic is off",
  thinking: "Thinking…",
  speaking: "Speaking…",
};

function setState(state) {
  document.querySelector("#assistant").dataset.state = state;
  document.querySelector("#status").textContent = STATES[state];
}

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

// Three moving dots while the agent works. The reply replaces them.
function addTypingDots() {
  const message = addMessage("bot", "");
  message.classList.add("typing");
  message.innerHTML = "<span></span><span></span><span></span>";
  return message;
}

function showError(text) {
  addMessage("bot", text).classList.add("error");
  openAssistant();
}

// One typed message (or a suggestion chip): to the voice agent while voice is on, else to
// POST /chat with the screen, which comes back changed
async function sendMessage(text) {
  text = text.trim();
  if (!text || waitingForReply) return;
  openAssistant();
  addMessage("user", text);
  if (room) {
    // Voice is on: the voice agent answers, by voice and in the chat, so there is one chat
    await room.localParticipant.sendText(text, { topic: "lk.chat" });
    return;
  }
  const input = document.querySelector("#chat-input");
  waitingForReply = true;
  input.disabled = true;
  setState("thinking");
  const reply = addTypingDots();
  const start = performance.now();
  try {
    const response = await fetch(`${AGENT_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: SESSION_ID, text, screen }),
    });
    if (!response.ok) throw new Error(`the agent server answered ${response.status}`);
    const data = await response.json();
    reply.classList.remove("typing");
    reply.textContent = data.reply;
    const time = document.createElement("small");
    time.textContent = `${((performance.now() - start) / 1000).toFixed(1)} s`;
    reply.append(time);
    screen = data.screen; // the agent's changes: new results, shortlist, page, ...
    render();
  } catch (error) {
    reply.classList.remove("typing");
    reply.textContent = `Error: ${error.message}. Is the agent server running at ${AGENT_URL}?`;
    reply.classList.add("error");
  }
  waitingForReply = false;
  setState("idle");
  scrollChatToEnd(); // the reply is longer than the dots it replaced
  input.disabled = false;
  input.focus();
}

document.querySelector("#chat-form").addEventListener("submit", (event) => {
  event.preventDefault(); // stay on this page
  const input = document.querySelector("#chat-input");
  if (!input.value.trim() || waitingForReply) return;
  sendMessage(input.value);
  input.value = "";
});

// ---------- Voice (Level 5): talk to the agent through LiveKit ----------
//
// "Talk" shows the consent note (FR-21). After "I agree", the page gets a LiveKit pass from
// the agent server and joins the room named after this session. The voice agent
// (agent/voice.py) joins it too. Both sides' words come back as text and appear in the chat.

const voiceMessages = {}; // a piece of speech's ID -> its message in the chat
let pageGreeting = null; // the page's own greeting, until the spoken greeting takes its place

async function startVoice() {
  agentState = "initializing";
  setState("connecting");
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
  // LiveKit's voice agent says what it is doing: listening, thinking or speaking
  room.on(LivekitClient.RoomEvent.ParticipantAttributesChanged, (changed) => {
    if (!changed["lk.agent.state"]) return;
    agentState = changed["lk.agent.state"];
    showVoiceState();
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
  if (!voiceMessages[id]) {
    // The agent greets out loud with the same words: shown once, if nothing came after them
    if (!fromUser && pageGreeting?.matches(":only-child")) pageGreeting.remove();
    pageGreeting = null;
    voiceMessages[id] = addMessage(fromUser ? "user" : "bot", "");
  }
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

// The orb and the words under the name follow the voice agent and the mic
function showVoiceState() {
  if (room === null) return setState("idle");
  if (agentState === "initializing") return setState("connecting");
  if (agentState === "thinking" || agentState === "speaking") return setState(agentState);
  setState(room.localParticipant.isMicrophoneEnabled ? "listening" : "muted");
}

// The mic button shows what a click will do: talk, mute, or turn the mic on again
function showMic() {
  const mic = document.querySelector("#mic");
  const micOn = room !== null && room.localParticipant.isMicrophoneEnabled;
  mic.innerHTML = icon(room !== null && !micOn ? "micOff" : "mic");
  if (room === null) mic.title = "Talk";
  else mic.title = micOn ? "Mute the mic" : "Turn the mic on";
  mic.classList.toggle("on", micOn);
  document.querySelector("#voice-end").hidden = room === null;
  showVoiceState();
}

// "Talk" and the mic button: the consent note comes first; with voice on, it mutes the mic
async function talk() {
  openAssistant();
  // Browsers give the mic only to https pages and to this computer, so a phone on the home
  // Wi-Fi (plain http) can type but not talk
  if (!window.isSecureContext) {
    showError("Voice needs an https address, or this computer. On a phone over Wi-Fi, type instead.");
    return;
  }
  if (room === null) {
    document.querySelector("#consent").showModal(); // the mic waits for "I agree"
    return;
  }
  await room.localParticipant.setMicrophoneEnabled(!room.localParticipant.isMicrophoneEnabled);
  showMic();
}

document.querySelector("#mic").addEventListener("click", talk);
document.querySelector("#voice-end").addEventListener("click", () => room?.disconnect());

document.querySelector("#consent").addEventListener("close", async (event) => {
  if (event.target.returnValue !== "agree") return;
  try {
    await startVoice();
  } catch (error) {
    showError(`Voice error: ${error.message}. Is the agent server running at ${AGENT_URL}?`);
    if (room) room.disconnect();
    room = null;
  }
  showMic();
});

// ---------- Start ----------

// Icons in index.html: each element with data-icon gets its icon in front
for (const element of document.querySelectorAll("[data-icon]")) {
  element.insertAdjacentHTML("afterbegin", icon(element.dataset.icon));
}
addCarPaints(); // the gradients of the car pictures (cars.js)
pageGreeting = addMessage("bot", "नमस्ते! किस city में और कितने budget तक की गाड़ी दिखाऊँ?");
showMic();
render();
