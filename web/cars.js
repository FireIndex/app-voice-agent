// The car pictures. The demo has no real photos (plan: never use the dataset's images), so
// each car is drawn: the shape comes from its body type, the paint from its model. The same
// model always gets the same paint, so every Maruti Alto 800 looks alike.

// Each paint: the body colour, a lighter top, a darker bottom, and the backdrop behind the car
const PAINTS = [
  { name: "blue", body: "#4c7dff", light: "#a3bfff", dark: "#2a50cf", backdrop: "#e8eeff" },
  { name: "yellow", body: "#ffc23d", light: "#ffe6a3", dark: "#d99400", backdrop: "#fff4d6" },
  { name: "green", body: "#2fbf71", light: "#93e8b9", dark: "#178a4b", backdrop: "#e1f5ea" },
  { name: "coral", body: "#ff6b57", light: "#ffb1a5", dark: "#cf3f2b", backdrop: "#ffebe7" },
  { name: "violet", body: "#8b6cff", light: "#c7b8ff", dark: "#5d3fd4", backdrop: "#eeeaff" },
  { name: "teal", body: "#19b5c9", light: "#86e1ec", dark: "#0b8393", backdrop: "#ddf4f7" },
  { name: "orange", body: "#ff8f3d", light: "#ffc697", dark: "#d36614", backdrop: "#ffeedf" },
  { name: "pink", body: "#f45da4", light: "#fba8cf", dark: "#c43578", backdrop: "#fde8f2" },
];

// Classic paints for the luxury makers: black, silver, white, navy and wine
const LUXURY_MAKERS = ["Mercedes-Benz", "BMW", "Audi", "Jaguar", "Porsche", "Bentley", "Volvo", "Mini"];
const LUXURY_PAINTS = [
  { name: "obsidian", body: "#2c303b", light: "#737b8f", dark: "#121419", backdrop: "#e8e9ee" },
  { name: "silver", body: "#aeb5c2", light: "#eef1f6", dark: "#6f7787", backdrop: "#eceef2" },
  { name: "pearl", body: "#e4e1da", light: "#ffffff", dark: "#a9a397", backdrop: "#f3f1ec" },
  { name: "navy", body: "#26375f", light: "#6176ad", dark: "#111a33", backdrop: "#e5e8f1" },
  { name: "wine", body: "#6e2233", light: "#b0566a", dark: "#3a0d18", backdrop: "#f2e6e9" },
];
const ALL_PAINTS = [...PAINTS, ...LUXURY_PAINTS];

// One side view per shape, facing right, in a 400 x 200 box. The wheels sit on y = 173.
// body and glass are SVG paths; pillars are x positions between the side windows.
const SHAPES = {
  hatchback: {
    body: "M74 150 L91 150 A31 31 0 0 1 153 150 L253 150 A31 31 0 0 1 315 150 L334 150 C342 150 346 145 346 138 L346 122 C346 113 341 107 332 105 L286 97 C278 95 271 91 265 85 L238 57 C234 53 229 52 223 52 L134 52 C125 52 119 55 114 60 L80 94 C74 100 70 108 69 116 L68 138 C68 145 70 150 74 150 Z",
    glass: "M132 60 L221 60 C225 60 228 62 231 65 L254 91 L92 93 L118 66 C121 62 126 60 132 60 Z",
    roof: 52, glassTop: 60, belt: 93, sill: 150, pillars: [182],
    wheels: [122, 284], wheelY: 148, wheelSize: 25, archSize: 31,
    handles: [[194, 104], [138, 104]],
    head: [336, 113], tail: [72, 102],
  },
  sedan: {
    body: "M46 150 L79 150 A31 31 0 0 1 141 150 L265 150 A31 31 0 0 1 327 150 L350 150 C358 150 362 145 362 138 L362 124 C362 115 357 110 348 108 L294 99 C285 97 278 93 271 88 L244 64 C240 61 235 60 229 60 L158 60 C150 60 144 62 139 66 L113 85 C109 88 104 89 98 89 L50 90 C46 90 43 92 42 96 L40 138 C40 145 42 150 46 150 Z",
    glass: "M158 67 L229 67 C233 67 236 69 239 72 L263 95 L117 95 L141 73 C146 69 151 67 158 67 Z",
    roof: 60, glassTop: 67, belt: 95, sill: 150, pillars: [192],
    wheels: [110, 296], wheelY: 148, wheelSize: 25, archSize: 31,
    handles: [[204, 106], [146, 106]],
    head: [352, 116], tail: [45, 98],
  },
  suv: {
    body: "M56 146 L80 146 A34 34 0 0 1 148 146 L258 146 A34 34 0 0 1 326 146 L346 146 C354 146 358 141 358 134 L358 112 C358 103 353 97 344 95 L298 88 C290 87 284 84 279 79 L257 51 C254 47 249 45 243 45 L98 45 C88 45 80 48 74 55 L59 76 C55 82 53 89 53 96 L52 134 C52 141 53 146 56 146 Z",
    glass: "M100 53 L241 53 C245 53 248 55 250 58 L270 85 L66 87 L77 66 C82 58 90 53 100 53 Z",
    roof: 45, glassTop: 53, belt: 87, sill: 146, pillars: [180, 118],
    wheels: [114, 292], wheelY: 145, wheelSize: 28, archSize: 34,
    handles: [[192, 99], [130, 99]],
    head: [347, 102], tail: [57, 92],
    rails: true, cladding: true,
  },
  muv: {
    body: "M42 148 L68 148 A32 32 0 0 1 132 148 L268 148 A32 32 0 0 1 332 148 L352 148 C360 148 364 143 364 136 L364 120 C364 111 359 105 350 103 L300 95 C291 93 284 89 277 83 L250 56 C246 52 241 50 235 50 L76 50 C66 50 58 54 53 61 L42 80 C39 86 38 92 38 98 L38 138 C38 144 39 148 42 148 Z",
    glass: "M80 58 L234 58 C238 58 241 60 244 63 L268 90 L49 92 L58 70 C62 62 70 58 80 58 Z",
    roof: 50, glassTop: 58, belt: 92, sill: 148, pillars: [198, 128],
    wheels: [100, 300], wheelY: 147, wheelSize: 26, archSize: 32,
    handles: [[210, 103], [140, 103]],
    head: [353, 110], tail: [42, 96],
    rails: true,
  },
  van: {
    body: "M46 151 L63 151 A29 29 0 0 1 121 151 L267 151 A29 29 0 0 1 325 151 L344 151 C352 151 356 146 356 139 L356 112 C356 104 352 98 345 95 L330 88 C324 85 320 80 318 74 L305 42 C302 37 297 34 291 34 L62 34 C52 34 45 41 45 51 L44 143 C44 148 45 151 46 151 Z",
    glass: "M64 42 L290 42 C294 42 297 44 298 47 L312 82 L53 84 L53 53 C53 47 58 42 64 42 Z",
    roof: 34, glassTop: 42, belt: 84, sill: 151, pillars: [130, 202, 262],
    wheels: [92, 296], wheelY: 150, wheelSize: 23, archSize: 29,
    handles: [[214, 96], [142, 96]],
    head: [347, 106], tail: [48, 98],
  },
  coupe: {
    body: "M50 151 L85 151 A31 31 0 0 1 147 151 L269 151 A31 31 0 0 1 331 151 L354 151 C362 151 366 146 366 139 L366 128 C366 120 361 115 352 113 L296 104 C284 102 276 99 268 94 L232 74 C226 71 220 70 212 70 L176 70 C160 70 146 74 132 81 L80 100 C70 104 58 104 50 106 C44 108 42 113 42 120 L42 141 C42 147 45 151 50 151 Z",
    glass: "M176 77 L212 77 C218 77 223 79 227 82 L255 100 L118 101 L138 89 C150 82 162 77 176 77 Z",
    roof: 70, glassTop: 77, belt: 101, sill: 151, pillars: [212],
    wheels: [116, 300], wheelY: 150, wheelSize: 25, archSize: 31,
    handles: [[222, 111]],
    head: [356, 121], tail: [45, 112],
  },
};

// Body types in our data -> the shape that draws them. Others get a sedan.
const SHAPE_OF = {
  Hatchback: "hatchback",
  Sedan: "sedan",
  "Luxury Vehicles": "sedan",
  Hybrids: "sedan",
  SUV: "suv",
  "Pickup Trucks": "suv",
  MUV: "muv",
  Wagon: "muv",
  Minivans: "van",
  Coupe: "coupe",
  Convertibles: "coupe",
};

// The same text always gives the same number, so a model always gets the same paint
function numberOf(text) {
  let number = 0;
  for (const char of text) number = (number * 31 + char.charCodeAt(0)) % 1000003;
  return number;
}

// A luxury maker's car gets a classic paint, every other car a bright one
function paintOf(car) {
  const paints = LUXURY_MAKERS.includes(car.carmaker) ? LUXURY_PAINTS : PAINTS;
  return paints[numberOf(car.model) % paints.length];
}

function wheel(x, y, size) {
  const rim = size * 0.62;
  // Five spokes, from the hub to the rim
  const spokes = [0, 72, 144, 216, 288].map((angle) => {
    const radians = (angle * Math.PI) / 180;
    const endX = x + Math.cos(radians) * rim * 0.92;
    const endY = y + Math.sin(radians) * rim * 0.92;
    return `<line x1="${x}" y1="${y}" x2="${endX.toFixed(1)}" y2="${endY.toFixed(1)}"/>`;
  });
  return `
    <circle cx="${x}" cy="${y}" r="${size}" fill="#1d2129"/>
    <circle cx="${x}" cy="${y}" r="${size - 3}" fill="none" stroke="#323845" stroke-width="2"/>
    <circle cx="${x}" cy="${y}" r="${rim}" fill="url(#car-rim)"/>
    <g stroke="#8d96a6" stroke-width="3" stroke-linecap="round">${spokes.join("")}</g>
    <circle cx="${x}" cy="${y}" r="${size * 0.17}" fill="#5d6575"/>`;
}

// The dark space inside a wheel arch, above the sill, so the wheel sits in the body
function wheelWell(x, sill, size) {
  return `<path d="M${x - size} ${sill} A${size} ${size} 0 0 1 ${x + size} ${sill} Z" fill="#1a1d24"/>`;
}

// The whole picture: an SVG of the car on its paint's backdrop. car needs body_type and model
// (and carmaker, for the luxury paints). paintName picks a paint by name instead, for
// pictures that are not a listing.
function carArt(car, extraClass = "", paintName = "") {
  const shape = SHAPES[SHAPE_OF[car.body_type] ?? "sedan"];
  const paint = ALL_PAINTS.find((one) => one.name === paintName) ?? paintOf(car);
  const [rear, front] = shape.wheels;
  const ground = shape.wheelY + shape.wheelSize;
  const doorLines = shape.pillars.map(
    (x) => `<line x1="${x}" y1="${shape.belt + 2}" x2="${x}" y2="${shape.sill - 6}"/>`,
  );
  const pillars = shape.pillars.map(
    (x) => `<rect x="${x - 3.5}" y="${shape.glassTop - 1}" width="7" height="${shape.belt - shape.glassTop + 2}" fill="url(#car-paint-${paint.name})"/>`,
  );
  const handles = shape.handles.map(
    ([x, y]) => `<rect x="${x}" y="${y}" width="15" height="4" rx="2" fill="${paint.dark}" opacity=".55"/>`,
  );
  // Roof rails sit on the roof: their lower edge touches it
  const rails = shape.rails
    ? `<path d="M${rear + 4} ${shape.roof - 1.5} L${front - 70} ${shape.roof - 1.5}" stroke="#2c313c" stroke-width="4" stroke-linecap="round"/>`
    : "";
  // A thin light line along the shoulder gives the side its shape
  const shoulder = `<path d="M${rear - 24} ${shape.belt + 9} L${front + 26} ${shape.belt + 13}" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".35"/>`;
  // SUVs get dark plastic around the arches
  const cladding = shape.cladding
    ? shape.wheels.map((x) => `<path d="M${x - shape.archSize - 4} ${shape.sill} A${shape.archSize + 4} ${shape.archSize + 4} 0 0 1 ${x + shape.archSize + 4} ${shape.sill}" fill="none" stroke="#2c313c" stroke-width="7" opacity=".8"/>`).join("")
    : "";
  const [headX, headY] = shape.head;
  const [tailX, tailY] = shape.tail;

  return `
    <div class="car-art ${extraClass}" style="--backdrop: ${paint.backdrop}">
      <svg viewBox="0 0 400 200" role="img" aria-label="Drawing of a ${car.body_type.toLowerCase()}">
        <ellipse cx="${(rear + front) / 2}" cy="${ground}" rx="${(front - rear) / 2 + 80}" ry="9" fill="#0d1220" opacity=".16" filter="url(#car-blur)"/>
        ${shape.wheels.map((x) => wheelWell(x, shape.sill, shape.archSize)).join("")}
        <path d="${shape.body}" fill="url(#car-paint-${paint.name})"/>
        ${shoulder}
        ${cladding}
        <path d="${shape.glass}" fill="url(#car-glass)"/>
        ${pillars.join("")}
        <g stroke="${paint.dark}" stroke-width="1.5" opacity=".45">${doorLines.join("")}</g>
        ${handles.join("")}
        ${rails}
        <ellipse cx="${headX}" cy="${headY}" rx="7" ry="4" fill="#fff6cf"/>
        <rect x="${tailX - 3}" y="${tailY}" width="7" height="12" rx="3" fill="#ff4f5e"/>
        ${shape.wheels.map((x) => wheel(x, shape.wheelY, shape.wheelSize)).join("")}
      </svg>
    </div>`;
}

// The gradients every picture uses, added to the page once. One copy, so no ID repeats.
function addCarPaints() {
  const paints = ALL_PAINTS.map(
    (paint) => `
      <linearGradient id="car-paint-${paint.name}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${paint.light}"/>
        <stop offset="0.5" stop-color="${paint.body}"/>
        <stop offset="0.53" stop-color="${paint.body}"/>
        <stop offset="1" stop-color="${paint.dark}"/>
      </linearGradient>`,
  );
  document.body.insertAdjacentHTML(
    "afterbegin",
    `<svg class="car-paints" aria-hidden="true"><defs>
      ${paints.join("")}
      <linearGradient id="car-glass" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#a9bad6"/>
        <stop offset="0.38" stop-color="#4b5c80"/>
        <stop offset="1" stop-color="#1f2840"/>
      </linearGradient>
      <radialGradient id="car-rim" cx="0.4" cy="0.35" r="0.75">
        <stop offset="0" stop-color="#f7f9fc"/>
        <stop offset="1" stop-color="#a7b0bf"/>
      </radialGradient>
      <filter id="car-blur" x="-20%" y="-200%" width="140%" height="500%">
        <feGaussianBlur stdDeviation="4"/>
      </filter>
    </defs></svg>`,
  );
}
