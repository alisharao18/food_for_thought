"""Light and dark themes for the Food For Thought prototype.

Every colour in the app's CSS comes from a CSS variable, so switching theme only swaps the variable values.
Selectors target Streamlit's stable data-testid attributes, so they also work for buttons with help tooltips."""

THEMES = {
    "light": {
        "scheme": "light",
        "bg": "#faf7f3", "bg-2": "#fffdfb", "glow": "rgba(252,128,25,.12)",
        "panel": "#ffffff", "card-a": "#ffffff", "card-b": "#fffaf5",
        "line": "#e9e2d9", "line-strong": "#d8d0c6",
        "ink": "#1d1b19", "ink-2": "#4c4843", "muted": "#6f6a63", "label": "#3b3732",
        "accent": "#fc8019", "accent-hover": "#e96f0c", "on-accent": "#ffffff",
        "btn-bg": "#ffffff", "btn-ink": "#1d1b19", "btn-border": "#ddd5cb", "btn-hover-bg": "#fff3e8",
        "input-bg": "#ffffff", "input-ink": "#1d1b19", "input-border": "#d9d1c7", "placeholder": "#9a948c",
        "menu-bg": "#ffffff", "menu-hover": "#fff3e8", "track": "#eee6dc",
        "chip-bg": "#fff1e6", "chip-ink": "#b25200", "chip-border": "#f7d3b3",
        "g-bg": "#e8f6ee", "g-ink": "#17703c", "g-border": "#bfe3cd",
        "r-bg": "#fdecea", "r-ink": "#b03224", "r-border": "#f2c3bc",
        "b-bg": "#edf3fa", "b-ink": "#2c5a86", "b-border": "#c8d8ea",
        "save": "#17703c",
        "banner-bg": "#fff5ec", "banner-border": "#f5cfae", "banner-ink": "#5b4535",
        "nav-bg": "rgba(250,247,243,.92)", "nav-ink": "#5f5a54", "fbbar-bg": "#ffffff",
        "tile-bg": "#ffffff", "note-bg": "#fff5ec", "note-border": "#f5cfae",
        "note-ink": "#5b4535", "alert-bg": "#ffffff", "shadow": "rgba(60,40,20,.12)",
    },
}

BTN_SECONDARY = ('[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-secondaryFormSubmit"],'
                 '[data-testid="stBaseLinkButton-secondary"],[data-testid="stBaseButton-minimal"]')
BTN_PRIMARY = '[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]'

BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&family=Playfair+Display:wght@500;600;700&display=swap');
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stMain"] {background:var(--bg)!important;color:var(--ink)!important;}
[data-testid="stAppViewContainer"] {background-image:radial-gradient(ellipse at 82% 2%,var(--glow),transparent 32%),linear-gradient(180deg,var(--bg) 0%,var(--bg-2) 100%)!important;}
#MainMenu, header[data-testid="stHeader"], footer, [data-testid="stToolbar"] {visibility:hidden;height:0;}
.block-container {max-width:1320px!important;width:100%;box-sizing:border-box;padding:1.1rem clamp(1rem,4vw,3.5rem) 6rem!important;}
html, body, [class*="css"], [data-testid="stMarkdownContainer"] {font-family:'Manrope',Arial,sans-serif!important;color:var(--ink);}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {color:var(--ink-2);}
[data-testid="stMarkdownContainer"] strong, [data-testid="stMarkdownContainer"] b {color:var(--ink);}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color:var(--muted)!important;}
h1,h2,h3,h4,h5,h6 {color:var(--ink)!important;letter-spacing:-.035em!important;}
h1,h2 {font-family:'Playfair Display',Georgia,serif!important;font-weight:500!important;}
hr {border-color:var(--line)!important;}
a {color:var(--accent)!important;}
div[data-testid="stHorizontalBlock"] {gap:.8rem;}
[data-testid="stHeaderActionElements"],.stMarkdown a.anchor-link {display:none!important;}

/* Buttons (selectors also match buttons wrapped in help tooltips) */
BTN_SECONDARY {border-radius:999px!important;border:1px solid var(--btn-border)!important;background:var(--btn-bg)!important;
  color:var(--btn-ink)!important;font-weight:650!important;min-height:2.7rem;font-size:.88rem!important;transition:all .2s ease;}
BTN_SECONDARY p {color:var(--btn-ink)!important;}
BTN_SECONDARY:hover {border-color:var(--accent)!important;background:var(--btn-hover-bg)!important;color:var(--accent)!important;}
BTN_SECONDARY:hover p {color:var(--accent)!important;}
BTN_PRIMARY {border-radius:999px!important;background:var(--accent)!important;border:1px solid var(--accent)!important;
  color:var(--on-accent)!important;font-weight:700!important;min-height:2.7rem;font-size:.88rem!important;}
BTN_PRIMARY p {color:var(--on-accent)!important;}
BTN_PRIMARY:hover {background:var(--accent-hover)!important;border-color:var(--accent-hover)!important;}
button:disabled, button:disabled p {opacity:.55;}

/* Keyboard focus: a visible ring on every interactive element (buttons and inputs) */
button:focus-visible, [data-testid="stBaseButton"]:focus-visible, [data-testid="stBaseLinkButton"]:focus-visible,
[data-testid="stPopover"] button:focus-visible, [data-testid="stDownloadButton"] button:focus-visible,
[data-testid="stFormSubmitButton"]:focus-visible {
  outline: 3px solid var(--accent)!important;
  outline-offset: 3px!important;
}
[data-testid="stTextInput"] input:focus-visible, [data-testid="stNumberInput"] input:focus-visible,
[data-testid="stTextArea"] textarea:focus-visible,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within,
[data-testid="stTimeInput"] input:focus-visible, [data-testid="stDateInput"] input:focus-visible {
  outline: 3px solid var(--accent)!important;
  outline-offset: 2px!important;
  border-color: var(--accent)!important;
  box-shadow: 0 0 0 4px var(--glow)!important;
}

/* Cards, forms, expanders, alerts */
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"] {background:linear-gradient(145deg,var(--card-a),var(--card-b))!important;
  border:1px solid var(--line)!important;border-radius:16px!important;}
div[data-testid="stForm"] {width:100%;max-width:100%;margin:0 auto;}
[data-testid="stExpander"] details {background:var(--panel)!important;border:1px solid var(--line)!important;border-radius:12px!important;}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary:hover, [data-testid="stExpander"] summary:focus,
[data-testid="stExpander"] summary:focus-visible {background:transparent!important;}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span {color:var(--ink)!important;}
[data-testid="stExpander"] summary:hover p, [data-testid="stExpander"] summary:hover span {color:var(--accent)!important;}
[data-testid="stAlertContainer"] {background:var(--alert-bg)!important;border:1px solid var(--line)!important;border-left:4px solid var(--accent)!important;}
[data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] div {color:var(--ink)!important;}
[data-testid="stToast"] {background:var(--panel)!important;color:var(--ink)!important;border:1px solid var(--line)!important;}
[data-testid="stToast"] p {color:var(--ink)!important;}
[data-testid="stTooltipContent"] {background:var(--menu-bg)!important;color:var(--ink)!important;border:1px solid var(--line)!important;}

/* Inputs */
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stTextArea"] textarea,
[data-testid="stTimeInput"] input, [data-testid="stDateInput"] input {background:var(--input-bg)!important;color:var(--input-ink)!important;-webkit-text-fill-color:var(--input-ink)!important;}
[data-testid="stTextInput"] div[data-baseweb="input"], [data-testid="stNumberInput"] div[data-baseweb="input"],
[data-testid="stTextArea"] div[data-baseweb="textarea"], [data-testid="stTimeInput"] div[data-baseweb="select"] > div,
[data-testid="stTimeInput"] div[data-baseweb="input"], [data-testid="stTimeInput"] div[data-baseweb="base-input"],
[data-testid="stSelectbox"] div[data-baseweb="select"] > div {background:var(--input-bg)!important;border-color:var(--input-border)!important;
  border-radius:10px!important;color:var(--input-ink)!important;}
[data-testid="stSelectbox"] div[data-baseweb="select"] *, [data-testid="stTimeInput"] div[data-baseweb="select"] * {color:var(--input-ink)!important;}
[data-testid="stSelectbox"] > div:last-child > div, [data-testid="stMultiSelect"] > div:last-child > div,
[data-testid="stTimeInputTimeDisplay"] {background:var(--input-bg)!important;border-color:var(--input-border)!important;border-radius:10px!important;}
[data-testid="stSelectbox"] > div:last-child input, [data-testid="stSelectbox"] > div:last-child span,
[data-testid="stSelectbox"] > div:last-child div, [data-testid="stSelectbox"] svg,
[data-testid="stTimeInputTimeDisplay"] span, [data-testid="stTimeInputTimeDisplay"] input {color:var(--input-ink)!important;-webkit-text-fill-color:var(--input-ink)!important;}
[data-testid="stTimeInputTimeDisplay"] input {background:transparent!important;}
input::placeholder, textarea::placeholder {color:var(--placeholder)!important;-webkit-text-fill-color:var(--placeholder)!important;opacity:1;}

/* Autofill: keep typed text visible in both themes */
input:-webkit-autofill, input:-webkit-autofill:focus, input:-webkit-autofill:hover,
textarea:-webkit-autofill, textarea:-webkit-autofill:focus, textarea:-webkit-autofill:hover,
select:-webkit-autofill, select:-webkit-autofill:focus, select:-webkit-autofill:hover {
  -webkit-text-fill-color: var(--input-ink)!important;
  caret-color: var(--input-ink)!important;
  background: var(--input-bg)!important;
  border-color: var(--input-border)!important;
  -webkit-box-shadow: 0 0 0 1000px var(--input-bg) inset!important;
}
[data-testid="stTextInput"] input:focus, [data-testid="stNumberInput"] input:focus,
[data-testid="stTextArea"] textarea:focus, [data-testid="stTimeInput"] input:focus,
[data-testid="stDateInput"] input:focus {
  border-color: var(--accent)!important;
  box-shadow: 0 0 0 3px var(--glow)!important;
}
[data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"] {background:var(--input-bg)!important;color:var(--input-ink)!important;}
[data-testid="stNumberInputContainer"] {border-color:var(--input-border)!important;}
[data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"],
[data-testid="stSelectboxVirtualDropdown"] {background:var(--menu-bg)!important;border:1px solid var(--line)!important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] {color:var(--ink)!important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] * {color:var(--ink)!important;}
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"] {background:var(--menu-hover)!important;}
[data-baseweb="popover"] li, [data-baseweb="popover"] [role="option"] {background:var(--menu-bg)!important;color:var(--ink)!important;}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] [role="option"][aria-selected="true"] {background:var(--menu-hover)!important;}
[data-testid="stWidgetLabel"] p, [data-testid="stCheckbox"] label p, [data-testid="stRadio"] label p,
[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p {color:var(--label)!important;}
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"], [data-testid="stSliderThumbValue"] {color:var(--muted)!important;}
[data-testid="stProgress"] [data-testid="stProgressBarTrack"] {background:var(--track)!important;}
[data-testid="stProgress"] p {color:var(--ink-2)!important;background:transparent!important;}
[data-testid="stProgress"] [role="progressbar"] div div {background:var(--accent)!important;}
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] p {color:var(--ink)!important;}

/* App-specific pieces */
.topbar {display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);padding:0 0 14px;margin:0 0 18px;color:var(--ink);}
.topbar .t {font-size:1.05rem;font-weight:800;letter-spacing:-.035em;color:var(--ink);}
    .topbar .s {font:12px 'DM Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-top:5px;}
    .pill {display:inline-block;color:var(--accent);border:1px solid var(--chip-border);border-radius:999px;padding:3px 8px;font:12px 'DM Mono',monospace;text-transform:uppercase;letter-spacing:.08em;margin-left:8px;vertical-align:middle;}
    .chip {display:inline-block;background:var(--chip-bg);color:var(--chip-ink);border:1px solid var(--chip-border);border-radius:999px;padding:3px 10px;font:12px 'DM Mono',monospace;margin:3px 5px 3px 0;}
.chip.g {background:var(--g-bg);color:var(--g-ink);border-color:var(--g-border)}
.chip.r {background:var(--r-bg);color:var(--r-ink);border-color:var(--r-border)}
.chip.b {background:var(--b-bg);color:var(--b-ink);border-color:var(--b-border)}
    .dish {font-weight:700;font-size:1rem;color:var(--ink)} .sub,.small {color:var(--muted);font-size:13px}
    .price {font-weight:800;font-size:1.2rem;color:var(--ink)} .save {color:var(--save);font-size:13px;font-weight:700}
.veg,.nonveg {display:inline-block;width:11px;height:11px;border:1.5px solid;border-radius:2px;margin-right:5px;position:relative;top:1px}
.veg{border-color:#4ca66a;background:radial-gradient(circle,#4ca66a 35%,transparent 40%)}
.nonveg{border-color:#e36c55;background:radial-gradient(circle,#e36c55 35%,transparent 40%)}
    .banner {background:var(--banner-bg);border:1px solid var(--banner-border);border-radius:12px;padding:12px 14px;font-size:13px;margin:8px 0;color:var(--banner-ink)}
.banner b {color:var(--ink)}
.pickup-code {background:var(--b-bg);border:2px solid var(--b-border);color:var(--b-ink);border-radius:10px;padding:14px 16px;font-size:1.3rem;font-weight:800;display:block;text-align:center;margin:12px 0;letter-spacing:.05em}

/* Navigation bar: desktop = sticky top row; mobile = fixed bottom tab bar */
.st-key-navbar {position:sticky;top:0;z-index:100;background:var(--nav-bg);backdrop-filter:blur(12px);border:1px solid var(--line);
  border-radius:14px;padding:8px 10px 10px;margin-bottom:22px;overflow-x:auto;scrollbar-width:none;
  display:flex!important;gap:6px;}
.st-key-navbar::-webkit-scrollbar {display:none;}
.st-key-navbar div[data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:6px!important;align-items:center;}
.st-key-navbar div[data-testid="stColumn"], .st-key-navbar div[data-testid="column"] {min-width:0!important;width:auto!important;flex:1 1 auto!important;}
.st-key-navbar button {border:0!important;background:transparent!important;color:var(--nav-ink)!important;
  border-radius:10px!important;min-height:auto!important;padding:.5rem .55rem!important;
  font:600 13px/1.25 'Manrope',Arial,sans-serif!important;text-transform:none!important;letter-spacing:normal!important;
  white-space:nowrap!important;display:flex!important;flex-direction:column!important;align-items:center!important;
  gap:4px!important;width:100%!important;}
.st-key-navbar button p {color:var(--nav-ink)!important;font:inherit!important;line-height:1.2!important;}
.st-key-navbar button:hover, .st-key-navbar button:hover p {background:var(--menu-hover)!important;color:var(--accent)!important;}
.st-key-navbar [data-testid="stBaseButton-primary"] {background:var(--accent)!important;color:var(--on-accent)!important;}
.st-key-navbar [data-testid="stBaseButton-primary"] p {color:var(--on-accent)!important;font-weight:700!important;}
.st-key-navbar [data-testid="stBaseButton-secondary"] {opacity:.95;}

/* Cart item-count badge */
    .nav-badge {display:inline-block;min-width:18px;height:18px;background:var(--accent);color:var(--on-accent);
      border-radius:50%;font:700 12px/18px 'DM Mono',monospace;text-align:center;line-height:18px;
      margin-left:6px;}

/* "More" popover menu entries keep the same readable styling */
.st-key-navbar [data-testid="stPopover"] button {font:600 13px/1.3 'Manrope',Arial,sans-serif!important;
  text-transform:none!important;justify-content:flex-start!important;}

/* Context strip: compact row of 3 tappable context chips */
.st-key-contextstrip {display:flex;gap:6px;margin:4px 0 8px;}
.st-key-contextstrip div[data-testid="stHorizontalBlock"] {flex-wrap:wrap!important;gap:6px!important;}
.st-key-contextstrip button {font:500 12px/1.3 'Manrope',Arial,sans-serif!important;text-transform:none!important;
  text-align:left!important;white-space:normal!important;padding:.45rem .6rem!important;border-radius:10px!important;
  border:1px solid var(--line)!important;background:var(--btn-bg)!important;color:var(--ink-2)!important;
  width:100%!important;min-height:auto!important;}
.st-key-contextstrip button p {color:var(--ink-2)!important;font:inherit!important;}
.st-key-contextstrip button:hover {border-color:var(--accent)!important;color:var(--accent)!important;}

/* Top controls (help + theme switch) */
.st-key-topctl div[data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;align-items:center;}
.st-key-topctl div[data-testid="stColumn"] {min-width:0!important;width:auto!important;flex:0 0 auto!important;}
.st-key-topctl div[data-testid="stColumn"]:first-child {flex:1 1 auto!important;}
[data-testid="stCheckbox"] [data-baseweb="checkbox"] > div:first-child {border-color:var(--line-strong);}

/* Sticky feedback bar */
.st-key-fbbar {position:fixed;bottom:0;left:50%;transform:translateX(-50%);z-index:1000;background:var(--fbbar-bg);width:100%;max-width:1320px;
  box-sizing:border-box;padding:10px 20px 14px;border-top:1px solid var(--line);box-shadow:0 -6px 20px var(--shadow);}
.st-key-fbbar button {background:var(--accent)!important;border:0!important;width:100%;}
.st-key-fbbar button p {color:var(--on-accent)!important;font-weight:750;}

/* Keep small button rows side by side on phones (card buttons, cart quantity) */
[class*="st-key-btns_"] div[data-testid="stHorizontalBlock"], [class*="st-key-cart_quantity_"] div[data-testid="stHorizontalBlock"]
  {flex-wrap:nowrap!important;gap:.5rem!important;align-items:center;}
[class*="st-key-btns_"] div[data-testid="stColumn"], [class*="st-key-cart_quantity_"] div[data-testid="stColumn"]
  {min-width:0!important;width:auto!important;flex:1 1 0!important;}
[class*="st-key-cart_quantity_"] div[data-testid="stColumn"]:last-child {flex:2 1 0!important;}

/* Results grid: two columns on wider screens */
.st-key-results_grid div[data-testid="stHorizontalBlock"] {gap:.9rem;}

/* Home quick-start tiles: responsive grid (2 columns mobile, 3 desktop) */
.st-key-tile_grid div[data-testid="stHorizontalBlock"] {display:grid!important;grid-template-columns:repeat(2,1fr)!important;gap:12px!important;}
.st-key-tile_grid div[data-testid="stColumn"] {width:auto!important;flex:none!important;min-width:0!important;}
@media (min-width: 900px) {.st-key-tile_grid div[data-testid="stHorizontalBlock"] {grid-template-columns:repeat(3,1fr)!important;}}
.st-key-tile_grid [data-testid="stVerticalBlockBorderWrapper"] {display:flex!important;flex-direction:column!important;height:100%;padding:1rem 1rem!important;}
.st-key-tile_grid [data-testid="stVerticalBlockBorderWrapper"] > div {flex:1 1 auto!important;}
.st-key-tile_grid button {width:100%!important;min-height:2.75rem!important;text-align:left!important;justify-content:flex-start!important;padding:.6rem .8rem!important;gap:.5rem!important;}

/* Checklist card */
.st-key-checklist_card [data-testid="stVerticalBlockBorderWrapper"] {padding:1rem 1rem!important;}
.st-key-checklist_card [data-testid="stVerticalBlock"] {gap:.35rem!important;}
.st-key-checklist_card button {min-height:2.75rem!important;font-size:15px!important;text-align:left!important;}
.st-key-checklist_card [data-testid="stBaseButton-secondary"] p {color:var(--ink-2)!important;}
.st-key-checklist_card [data-testid="stBaseButton-secondary"]:hover p {color:var(--accent)!important;}

/* Walkthrough card: larger type, clear step, no hover dependency */
.st-key-walkthrough_card [data-testid="stVerticalBlockBorderWrapper"] {padding:1.4rem 1.4rem 1.1rem!important;}
.st-key-walkthrough_card [data-testid="stMarkdownContainer"] p {font-size:1.05rem!important;line-height:1.7!important;}
.st-key-walkthrough_card h3 {font-size:1.55rem!important;line-height:1.25!important;}
.st-key-walkthrough_actions button {min-height:2.9rem!important;font-size:15px!important;}

/* Editorial hero and tiles */
.hero-kicker {font:12px 'DM Mono',monospace;letter-spacing:.18em;text-transform:uppercase;color:var(--accent);margin:0 0 18px;}
.hero-title {font-family:'Manrope',Arial,sans-serif;font-weight:800;font-size:clamp(3rem,6.5vw,6.2rem);line-height:.94;letter-spacing:-.075em;color:var(--ink);max-width:1050px;margin:0 0 18px;}
.hero-title em {color:var(--accent);font-style:normal;}
.hero-copy {font-size:clamp(1rem,1.6vw,1.25rem);color:var(--muted);max-width:530px;line-height:1.65;margin-bottom:20px;}
.section-tag {font:12px 'DM Mono',monospace;letter-spacing:.15em;text-transform:uppercase;color:var(--accent);}
.hero-visual {position:relative;min-height:390px;height:clamp(300px,38vw,470px);overflow:hidden;border-radius:22px;border:1px solid var(--line);background:#21130d;box-shadow:0 24px 70px var(--shadow);}
.hero-visual:before {content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.02) 30%,rgba(0,0,0,.72) 100%),url('https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=1400&q=85') center/cover;transform:scale(1.015);}
.hero-visual:after {content:'';position:absolute;inset:0;background:linear-gradient(125deg,rgba(252,128,25,.18),transparent 48%);pointer-events:none;}
.hero-visual-label {position:absolute;z-index:1;left:22px;right:22px;bottom:20px;display:flex;align-items:end;justify-content:space-between;gap:12px;}
.hero-visual-label strong {display:block;color:#fff;font-size:clamp(1.25rem,2.2vw,2rem);line-height:1.05;letter-spacing:-.04em;}
.hero-visual-label span {font:12px 'DM Mono',monospace;color:#f7c6a7;text-transform:uppercase;letter-spacing:.12em;}
.feature-strip {display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 34px;}
.feature-tile {border:1px solid var(--line);border-radius:13px;padding:14px 16px;background:var(--tile-bg);}
.feature-tile b {display:block;color:var(--ink);font-size:.88rem;margin-bottom:4px;}
.feature-tile span {display:block;color:var(--muted);font-size:13px;line-height:1.5;}
.food-photo-row {display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0 26px;}
.food-photo {height:150px;border-radius:13px;overflow:hidden;position:relative;border:1px solid var(--line);background:#1b1714;}
.food-photo:before {content:'';position:absolute;inset:0;background-size:cover;background-position:center;transition:transform .35s ease;}
.food-photo:hover:before {transform:scale(1.05);}
.food-photo:nth-child(1):before {background-image:linear-gradient(0deg,rgba(0,0,0,.6),transparent 65%),url('https://images.unsplash.com/photo-1563379091339-03246963d96c?auto=format&fit=crop&w=800&q=80');}
.food-photo:nth-child(2):before {background-image:linear-gradient(0deg,rgba(0,0,0,.6),transparent 65%),url('https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=800&q=80');}
.food-photo:nth-child(3):before {background-image:linear-gradient(0deg,rgba(0,0,0,.6),transparent 65%),url('https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=800&q=80');}
.food-photo span {position:absolute;bottom:12px;left:14px;color:#fff;font-weight:750;font-size:.9rem;z-index:1;}
.prototype-note {border:1px solid var(--note-border);background:var(--note-bg);border-radius:12px;padding:12px 14px;color:var(--note-ink);font-size:.78rem;line-height:1.55;margin:18px 0;}
.prototype-note b {color:var(--ink);}

@media(max-width:800px){.feature-strip{grid-template-columns:1fr}.food-photo-row{grid-template-columns:1fr 1fr}.food-photo:nth-child(3){display:none}
  .hero-visual{min-height:250px;height:260px}}
@media(max-width:760px){
 .block-container{padding:0.75rem .8rem 9rem!important}
 .topbar{display:block}.topbar > .s{display:none}
 .hero-title{font-size:clamp(2.65rem,13vw,4.5rem)!important;line-height:.98!important}
 .hero-copy{font-size:.98rem!important}
 .food-photo{height:125px!important}
 .st-key-navbar{position:fixed!important;bottom:0!important;left:0!important;right:0!important;top:auto!important;
   margin:0!important;border-radius:0!important;border-left:0!important;border-right:0!important;border-bottom:0!important;
   padding:8px 8px max(10px,env(safe-area-inset-bottom))!important;overflow-x:auto!important;}
 .st-key-navbar div[data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:8px!important;align-items:center;}
 .st-key-navbar button{font-size:13px!important;min-height:3rem!important;padding:.55rem .6rem!important;
   gap:6px!important;}
 .st-key-navbar div[data-testid="stColumn"], .st-key-navbar div[data-testid="column"] {flex:0 0 auto!important;width:auto!important;}
 .st-key-fbbar{bottom:9rem!important;padding:8px 12px max(10px,env(safe-area-inset-bottom))!important;}
 iframe{max-width:100%!important}
 /* Stack login hero and topctl columns on phones */
 .st-key-login_hero div[data-testid="stHorizontalBlock"] {flex-direction:column!important;gap:.8rem!important;align-items:flex-start!important;}
 .st-key-login_hero div[data-testid="stColumn"] {width:100%!important;flex:none!important;min-width:0!important;}
 .st-key-topctl div[data-testid="stHorizontalBlock"] {flex-direction:column!important;gap:.6rem!important;align-items:flex-start!important;}
 .st-key-topctl div[data-testid="stColumn"] {width:100%!important;flex:none!important;min-width:0!important;}
 .st-key-topctl div[data-testid="stColumn"]:first-child {flex:none!important;}
}
@media(max-width:520px){.food-photo-row{grid-template-columns:1fr}.food-photo:nth-child(2){display:none}}
@media(hover:none){.food-photo:hover:before{transform:none}}
"""


def _expand(css: str, token: str, selectors: str) -> str:
    """Replace TOKEN<suffix> with each selector + suffix (so 'TOKEN:hover p' applies to every selector)."""
    import re
    parts = selectors.split(",")
    return re.sub(token + r"([^,{]*)\{", lambda m: ",".join(p + m.group(1).rstrip() for p in parts) + " {", css)


BASE_CSS = _expand(_expand(BASE_CSS, "BTN_SECONDARY", BTN_SECONDARY), "BTN_PRIMARY", BTN_PRIMARY)


def theme_css(name: str = "light") -> str:
    t = THEMES.get(name, THEMES["light"])
    variables = ";".join(f"--{k}:{v}" for k, v in t.items() if k != "scheme")
    return f"<style>:root{{color-scheme:{t['scheme']};{variables}}}{BASE_CSS}</style>"
