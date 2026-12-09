// A draft uses the same renderer and drag controls as the finalized board.
const baseKeys = Object.keys(names);
const muniNames = {
  muniLabel: "Third stop label",
  muniValue: "Third stop arrival",
  muniFollow: "Third stop following",
};
const bikeNames = {
  bikeLabel1: "First station label",
  bikeCount1: "First e-bike count",
  bikeLabel2: "Second station label",
  bikeCount2: "Second e-bike count",
};
let boardRows = null;
let feed = { source: "configured" },
  bikes = [],
  baseline = null,
  busy = false;

function exportDesign() {
  if (boardRows)
    return {
      version: 2,
      title: values.title,
      badge: values.badge,
      rows: boardRows,
      fields,
    };
  if (feed.source === "configured" && !feed.muni && !bikes.length)
    return fields;
  return { version: 1, fields, feed, bikes };
}
function current() {
  return structuredClone({
    fields,
    boardRows,
    values,
    feed,
    bikes,
    selected,
    preset: el("preset").value,
    source: el("source").value,
  });
}
function restore(state) {
  ({ fields, boardRows, values, feed, bikes, selected } =
    structuredClone(state));
  el("preset").value = state.preset;
  el("source").value = state.source;
  sync();
}
let capacityPlan=null;
const offlineEditor=location.protocol==="file:";
function readingText(row) {
  const spec = sources[row.source];
  const station = catalog[spec.catalog].find(entry => entry[1] === row.station);
  const place = row.saved ? row.label : station?.[0] || row.query || "Choose station";
  const direction = spec.directionNames?.[row.direction] || row.direction;
  const detail = [row.line, direction, spec.metrics[row.metric]].filter(Boolean).join(" ");
  return [spec.name, place, detail].filter(Boolean).join(" · ");
}
function readingList() {
  const rows=inferredRows();
  el("readings").replaceChildren(...rows.map((row,i)=>{
    if(baseline){
      const line=document.createElement("div");
      line.className="reading";
      line.textContent=readingText(row);
      if (!row.saved) {
        const label=document.createElement("small");
        label.textContent=row.label;
        line.append(label);
      }
      return line;
    }
    const button=document.createElement("button"),detail=document.createElement("small");
    detail.textContent="Edit";button.append(readingText(row),detail);button.disabled=busy;
    button.onclick=()=>{
      const originalFields=structuredClone(fields);
      stage({rows,summary:"Edit this reading, then keep or discard your change."});
      if(!baseline.boardRows){
        const aliases=baseline.feed.muni?["muniLabel","muniValue","muniFollow"]:[];
        for(let j=0;j<baseline.bikes.length && baseline.feed.source!=="ebikes";j++)
          aliases.push("bikeLabel"+(j+1),"bikeCount"+(j+1),null);
        for(const key of Object.keys(fields)){
          if(originalFields[key])fields[key]=originalFields[key];
          else {
            const [,part,index]=key.match(/^(label|value|follow)(\d+)$/)||[];
            const alias=aliases[(Number(index)-3)*3+["label","value","follow"].indexOf(part)];
            fields[key]=originalFields[alias]||[0,0,0,0];
          }
        }
        refresh();
      }
      const groups=el("stations").querySelectorAll("details");
      groups.forEach((g,j)=>g.open=j===i);groups[i].querySelector("summary").focus();};
    return button;
  }));
}
function chooseReadings(plan) {
  capacityPlan=plan;
  const rows=plan.rows,inputs=[];
  el("choices").replaceChildren(...rows.map((row,i)=>{
    const label=document.createElement("label"), box=document.createElement("input");
    box.type="checkbox";box.checked=true;inputs.push(box);label.append(box,readingText(row));return label;
  }));
  function count(){
    const n=inputs.filter(box=>box.checked).length;
    el("capacityHint").textContent=n>4?"Uncheck "+(n-4)+" to fit the four-reading board.":n+" of 4 readings selected.";
    el("continue").disabled=n===0||n>4;
  }
  inputs.forEach(box=>box.onchange=count);count();sync();
  el("continue").onclick=()=>{
    const selected=rows.filter((_,i)=>inputs[i].checked);
    capacityPlan=null;
    try{stage({...plan,rows:selected,edits:[],summary:"Review the readings you selected."})}catch(e){sync();message(e.message)}
  };
}
el("cancelChoice").onclick=()=>{capacityPlan=null;sync()};
function sync() {
  const picker = el("field");
  picker.replaceChildren(
    ...Object.keys(fields).map(
      (key) =>
        new Option(names[key] || bikeNames[key] || muniNames[key] || key, key),
    ),
  );
  if (!fields[selected]) selected = "value1";
  el("draft").hidden = !baseline;
  el("propose").textContent = busy ? "Generating preview…" : "Preview change";
  el("request").readOnly = busy;
  el("compose").hidden = !!baseline || !!capacityPlan;
  el("capacity").hidden = !capacityPlan;
  el("chat").hidden = !offlineEditor;
  el("offlineNote").hidden = !offlineEditor;
  el("readingsTitle").textContent = baseline ? "On your proposed board" : "On your board";
  readingList();
  if (baseline) {
    const missing = boardRows.filter(row => !row.saved && !row.station).length;
    const duplicate = duplicateBikes(boardRows);
    el("nextStep").textContent = missing ? "Choose the missing stations to continue." :
      duplicate ? "Choose a different station for each e-bike count." :
      valid(exportDesign()) ? "Ready to download for your board." : "Complete the route, direction and board labels to continue.";
  }
  el("files").hidden = !!baseline;
  el("previewTitle").textContent = baseline
    ? "Proposed board"
    : "Board preview";
  el("source").closest("label").hidden = !!boardRows;
  el("source").disabled =
    !!boardRows ||
    !!baseline ||
    !!feed.muni ||
    feed.source !== "configured" ||
    !!bikes.length;
  el("save").disabled = el("load").disabled = !!baseline || busy;
  el("discard").disabled = busy;
  el("apply").disabled = busy || (!!baseline && (!valid(exportDesign()) || duplicateBikes(boardRows)));
  el("propose").disabled =
    el("bikeExample").disabled =
    el("addReading").disabled =
    el("startBoard").disabled =
    el("onlyBikes").disabled =
    el("subExample").disabled =
      busy;
  refresh();
}
function shortLabel(name) {
  return name
    .toUpperCase()
    .replace(/[^A-Z0-9]/g, "")
    .slice(0, 4);
}
function bindPreview() {
  if (feed.muni)
    Object.assign(values, {
      muniLabel: feed.muni.label,
      muniValue: feed.muni.id ? "5:30" : "--",
      muniFollow: feed.muni.id ? "14" : "",
    });
  if (feed.source === "subway" || feed.source === "ebikes") {
    el("source").value = feed.source;
    const data =
      feed.source === "subway"
        ? [feed.line || "?", "SUBWAY", "N", "S", "3:24", "6:10", "8", "12"]
        : ["SF", "E-BIKES", bikes[0].label, bikes[1].label, "4", "7", "", ""];
    baseKeys.forEach((key, i) => (values[key] = data[i]));
  }
  if (bikes.length && feed.source !== "ebikes") {
    Object.assign(values, {
      bikeLabel1: bikes[0].label,
      bikeCount1: "4",
      bikeLabel2: bikes[1].label,
      bikeCount2: "7",
    });
  }
}
function valid(data) {
  if (data.version === 2) return validRows(data);
  const wrapped = data.version === 1,
    f = wrapped ? data.fields : data;
  const source = wrapped ? data.feed.source : "configured",
    stations = wrapped ? data.bikes : [];
  if (
    !["configured", "subway", "ebikes"].includes(source) ||
    !Array.isArray(stations) ||
    ![0, 2].includes(stations.length)
  )
    return false;
  if (source === "ebikes" && !stations.length) return false;
  if (
    stations.length &&
    (stations[0].id === stations[1].id ||
      stations.some(
        (s) =>
          !catalog.bikes.some((r) => r[1] === s.id) ||
          !/^[-A-Z0-9 ]{1,4}$/.test(s.label),
      ))
  )
    return false;
  if (
    source === "subway" &&
    !catalog.subway.some(
      (r) => r[1] === data.feed.station && r[2].includes(data.feed.line),
    )
  )
    return false;
  const muni = data.feed?.muni;
  if (
    muni &&
    (source !== "configured" ||
      stations.length ||
      !/^[-A-Z0-9 ]{1,4}$/.test(muni.label) ||
      !catalog.muni.some(
        (row) => row[1] === muni.id && row[2].includes(muni.line),
      ))
  )
    return false;
  const keys = baseKeys.concat(
    muni ? Object.keys(muniNames) : [],
    stations.length && source !== "ebikes" ? Object.keys(bikeNames) : [],
  );
  return (
    Object.keys(f).length === keys.length &&
    keys.every(
      (k) =>
        Array.isArray(f[k]) &&
        [4, 5].includes(f[k].length) &&
        f[k].every(
          (n, i) =>
            Number.isInteger(n) && n >= 0 && n <= [63, 31, 2, 16777215, 1][i],
        ) &&
        (f[k].length === 4 || f[k][4] === 1),
    )
  );
}
function importDesign(data) {
  if (!valid(data)) throw Error("Invalid layout");
  boardRows = data.version === 2 ? structuredClone(data.rows) : null;
  feed = data.feed || { source: "configured" };
  bikes = data.bikes || [];
  fields = data.fields || data;
  el("preset").value = "custom";
  baseline = null;
  if (boardRows) {
    values.title = data.title;
    values.badge = data.badge;
    rowSamples();
  } else bindPreview();
  sync();
}
function restoreFinalized() {
  try {
    const saved = JSON.parse(localStorage.getItem("n-time.final.v1"));
    if (saved && valid(saved.design)) {
      el("source").value = saved.source;
      setSample();
      importDesign(saved.design);
    }
  } catch {}
}
function message(text) {
  el("message").textContent = text;
}
function chooseStation(query, rows) {
  if (!query) return null;
  const q = query.toLowerCase();
  const exact = rows.filter(
    (r) => r[0].toLowerCase() === q || r[1].toLowerCase() === q,
  );
  const matches = exact.length
    ? exact
    : rows.filter((r) => r[0].toLowerCase().includes(q));
  return matches.length === 1 ? matches[0] : null;
}
function inferredRows() {
  if (boardRows) return structuredClone(boardRows);
  let rows;
  if (feed.source === "subway")
    rows = ["N", "S"].map((direction) => ({
      source: "subway",
      station: feed.station,
      line: feed.line,
      direction,
      metric: "arrivals",
      label: direction,
    }));
  else if (feed.source === "ebikes") rows = [];
  else
    rows = [1, 2].map((i) => ({
      source: "muni",
      saved: i,
      label: values["label" + i],
      metric: "arrivals",
    }));
  if (feed.muni)
    rows.push({
      source: "muni",
      station: feed.muni.id,
      line: feed.muni.line,
      metric: "arrivals",
      label: feed.muni.label,
    });
  for (const b of bikes)
    rows.push({
      source: "lyft",
      station: b.id,
      label: b.label,
      metric: "ebikes",
    });
  return rows;
}
function fieldKeys(n) {
  const keys = ["badge", "title"];
  for (let i = 1; i <= n; i++)
    for (const part of ["label", "value", "follow"]) keys.push(part + i);
  return keys;
}
function rowLayout(n, style) {
  const keys = fieldKeys(n),
    result = {};
  if (n <= 2) {
    const preset = presets[style] || presets.classic;
    for (const key of keys) result[key] = structuredClone(preset[key]);
    return result;
  }
  result.badge = [0, 0, n === 4 ? 0 : 1, 0xff9900];
  result.title = [12, 0, n === 4 ? 0 : 1, 0xe5e5da];
  for (let i = 1; i <= n; i++) {
    const y = 8 * (i - (n === 4 ? 1 : 0));
    for (const [key, x, color] of [
      ["label", 0, 0x20cfff],
      ["value", 22, 0xe5e5da],
      ["follow", 50, 0xff9900],
    ])
      result[key + i] = [x, y, 1, color];
  }
  return result;
}
function validGeometry(f, keys) {
  return (
    Object.keys(f).length === keys.length &&
    keys.every(
      (k) =>
        Array.isArray(f[k]) &&
        (f[k].length === 4 || (f[k].length === 5 && f[k][4] === 1)) &&
        f[k].every(
          (n, i) =>
            Number.isInteger(n) && n >= 0 && n <= [63, 31, 2, 0xffffff, 1][i],
        ),
    )
  );
}
function duplicateBikes(rows) {
  const keys = rows.filter(r => r.source === "lyft" && r.station).map(r => r.station + "/" + r.metric);
  return new Set(keys).size !== keys.length;
}
function validRows(data) {
  return (
    typeof data.title === "string" &&
    data.title.length <= 8 &&
    typeof data.badge === "string" &&
    data.badge.length <= 2 &&
    Array.isArray(data.rows) &&
    data.rows.length >= 1 &&
    data.rows.length <= 4 &&
    validGeometry(data.fields, fieldKeys(data.rows.length)) &&
    data.rows.every((row) => {
      const spec = sources[row.source];
      if (
        !spec ||
        !Object.hasOwn(spec.metrics, row.metric) ||
        !/^[A-Z0-9 -]{1,4}$/.test(row.label)
      )
        return false;
      if (row.saved) return row.source === "muni" && [1, 2].includes(row.saved);
      const stop = catalog[spec.catalog].find((r) => r[1] === row.station);
      return (
        !!stop &&
        (!spec.route || stop[2].includes(row.line)) &&
        (!spec.directions || spec.directions.includes(row.direction))
      );
    })
  );
}
function rowSamples() {
  boardRows.forEach((r, i) => {
    const ready = r.saved || r.station;
    const n = i + 1;
    values["label" + n] = r.label;
    values["value" + n] = ready
      ? r.metric !== "arrivals"
        ? String(4 + i)
        : ["4:12", "11:25", "5:30", "8:10"][i]
      : "--";
    values["follow" + n] =
      ready && r.metric === "arrivals" ? String(12 + i * 2) : "";
  });
}
let pairedSubway = false;
function stationControls() {
  const holder = el("stations");
  holder.replaceChildren();
  for (const [idx, row] of boardRows.entries()) {
    const spec = sources[row.source],
      group = document.createElement("details");
    const directory = catalog[spec.catalog];
    const station = directory.find((entry) => entry[1] === row.station);
    const complete =
      row.saved ||
      (station &&
        (!spec.route || station[2].includes(row.line)) &&
        (!spec.directions || spec.directions.includes(row.direction)) &&
        Object.hasOwn(spec.metrics, row.metric));
    if (pairedSubway && idx === 1) continue;
    group.open = !complete;
    const legend = document.createElement("summary");
    function heading() {
      const selectedStation = directory.find(
        (entry) => entry[1] === row.station,
      );
      if (pairedSubway) {
        legend.textContent = "NYC subway · both directions";
        return;
      }
      legend.textContent =
        idx +
        1 +
        ". " +
        spec.name +
        " · " +
        (row.saved
          ? row.label + " · configured Muni stop"
          : selectedStation?.[0] || "Choose station");
    }
    heading();
    group.append(legend);
    holder.append(group);
    const add = (text, control) => {
      const l = document.createElement("label");
      control.setAttribute("aria-label", text);
      l.append(text, control);
      group.append(l);
    };
    const update = () => {
      if (pairedSubway) {
        const partner = boardRows[1];
        Object.assign(partner, {station: row.station, query: row.query, line: row.line});
      }
      heading();
      rowSamples();
      sync();
    };
    if (row.saved) {
      const p = document.createElement("p");
      p.textContent = "Uses configured stop " + row.saved + ".";
      group.append(p);
      const replace = document.createElement("button");
      replace.textContent = "Choose another stop";
      replace.onclick = () => {
        delete row.saved;
        stationControls();
        update();
      };
      group.append(replace);
    } else {
      const rows = catalog[spec.catalog],
        search = document.createElement("input"),
        list = document.createElement("div");
      const duplicateNames = new Set(),
        seen = new Set();
      for (const r of rows) {
        if (seen.has(r[0])) duplicateNames.add(r[0]);
        seen.add(r[0]);
      }
      const display = (r) =>
        r[0] +
        (r[2] ? " · " + r[2].join("/") : "") +
        (duplicateNames.has(r[0]) ? " · " + r[1] : "");
      const known = rows.find((r) => r[1] === row.station);
      search.value = known ? display(known) : row.query || "";
      search.placeholder = "Type a station name or ID";
      list.id = "matches-" + idx;
      list.className = "matches";
      search.autocomplete = "off";
      function options(q) {
        const term = q.trim().toLowerCase();
        const matches = rows.filter(
          (r) =>
            r[0].toLowerCase().includes(term) || r[1].toLowerCase() === term,
        );
        list.replaceChildren();
        if (!term || row.station) return;
        for (const match of matches.slice(0, 8)) {
          const option = document.createElement("button");
          option.textContent = display(match);
          option.onclick = () => {
            search.value = display(match);
            search.oninput();
            search.focus();
          };
          list.append(option);
        }
        if (!matches.length) list.textContent = "No matching stations. Try a name or station ID.";
      }
      options(search.value);
      function select(key, caption, choices) {
        const input = document.createElement("select");
        const populate = (items) => {
          input.replaceChildren(
            new Option("Choose…", ""),
            ...items.map(([id, text]) => new Option(text, id)),
          );
          input.value = row[key] || "";
          input.disabled = !items.length;
        };
        populate(choices);
        input.onchange = () => {
          row[key] = input.value;
          update();
        };
        add(caption, input);
        return populate;
      }
      const stationNumber = boardRows.slice(0, idx + 1).filter(r => r.source === "lyft").length;
      const question = row.source === "lyft" ? "Which Lyft station for count " + stationNumber + "?" : "Which " + spec.name + " station?";
      add(question, search);
      group.append(list);
      const routeOptions = spec.route
        ? select(
            "line",
            "Route",
            (known?.[2] || []).map((x) => [x, x]),
          )
        : null;
      if (spec.directions && !pairedSubway)
        select(
          "direction",
          "Direction",
          spec.directions.map((x) => [
            x,
            spec.directionNames?.[x] || x,
          ]),
        );
      if (Object.keys(spec.metrics).length > 1)
        select("metric", "Show", Object.entries(spec.metrics));
      search.oninput = () => {
        const q = search.value.trim(),
          exact = rows.find((r) => display(r) === q || r[1] === q);
        const byName = rows.filter(
          (r) => r[0].toLowerCase() === q.toLowerCase(),
        );
        const match = exact || (byName.length === 1 ? byName[0] : null);
        row.station = match?.[1] || "";
        row.query = match?.[0] || q;
        options(row.query);
        if (routeOptions) {
          const lines = match?.[2] || [];
          if (!lines.includes(row.line))
            row.line = lines.length === 1 ? lines[0] : "";
          routeOptions(lines.map((x) => [x, x]));
        }
        update();
      };
    }
    if (pairedSubway) continue;
    const label = document.createElement("input");
    label.value = row.label;
    label.maxLength = 4;
    label.oninput = () => {
      row.label = label.value.toUpperCase().replace(/[^A-Z0-9 -]/g, "");
      label.value = row.label;
      update();
    };
    add("Board label", label);
  }
}
function stage(plan) {
  if (plan.question) {
    if (typeof plan.question !== "string" || !plan.question.trim())
      throw Error("Missing clarification question.");
    conversation.push({
      request: el("request").value,
      question: plan.question,
    });
    el("requestLabel").textContent = plan.question;
    el("request").value = "";
    el("request").placeholder = "";
    el("request").focus();
    message("");
    return;
  }
  if(Array.isArray(plan.rows) && plan.rows.length>4 && plan.rows.every(row=>Object.hasOwn(sources,row.source)))return chooseReadings(plan);
  if (!Array.isArray(plan.rows) || !plan.rows.length || plan.rows.length > 4)
    throw Error("Choose one to four rows for this panel.");
  const next = plan.rows.map((item, i) => {
    const spec = sources[item.source];
    if (!spec) throw Error("Choose a listed service for each row.");
    const row = { ...item };
    const savedRef = /^saved:([12])$/.exec(row.station || "");
    if (row.source === "muni" && savedRef) {
      row.saved = Number(savedRef[1]);
      delete row.station;
    }
    row.label = String(row.label || "R" + (i + 1))
      .toUpperCase()
      .slice(0, 4);
    row.metric ||=
      Object.keys(spec.metrics).length === 1
        ? Object.keys(spec.metrics)[0]
        : "";
    if (row.saved) {
      if (item.source !== "muni" || ![1, 2].includes(row.saved))
        throw Error("Unknown saved stop.");
      return row;
    }
    const directory = catalog[spec.catalog],
      query = String(row.station || row.query || "");
    const match = chooseStation(query, directory);
    row.station = match?.[1] || "";
    row.query = match?.[0] || query;
    if (spec.route && !(match?.[2] || []).includes(row.line))
      row.line = match?.[2]?.length === 1 ? match[2][0] : "";
    return row;
  });
  const keys = fieldKeys(next.length);
  const geometry =
    !plan.preset && validGeometry(fields, keys)
      ? structuredClone(fields)
      : rowLayout(next.length, plan.preset);
  for (const edit of plan.edits || []) {
    if (!keys.includes(edit.field)) throw Error("Unknown display field.");
    ["x", "y", "scale", "color"].forEach((key, i) => {
      if (edit[key] != null) geometry[edit.field][i] = edit[key];
    });
  }
  if (!validGeometry(geometry, keys))
    throw Error("A field is outside the panel.");
  baseline ||= current();
  pairedSubway = next.length === 2 && next.every(r => r.source === "subway" && !r.station && !r.query && !r.line)
    && new Set(next.map(r => r.direction)).size === 2 && next.every(r => ["N", "S"].includes(r.direction));
  boardRows = next;
  fields = geometry;
  values.title = String(plan.title ?? values.title)
    .toUpperCase()
    .slice(0, 8);
  values.badge = String(plan.badge ?? values.badge)
    .toUpperCase()
    .slice(0, 2);
  el("summary").textContent =
    plan.summary || "Review the rows and select any missing stations.";
  el("preset").value = plan.preset || "custom";
  resetConversation();
  rowSamples();
  stationControls();
  sync();
  message("");
  const firstQuestion = el("stations").querySelector("details[open] input");
  (firstQuestion || el("review")).focus();
}
const defaultPrompt = el("request").placeholder;
let conversation = [];
function resetConversation() {
  conversation = [];
  el("requestLabel").textContent = "What would you like to see?";
  el("request").placeholder = defaultPrompt;
}
function instruction() {
  const request = el("request").value.trim();
  if (!request) throw Error("Type your board change in the request box above first.");
  return (
    'Design a 64x32 transit board. Respond with JSON only; never execute tools. Describe the entire desired board, not an edit opcode. Use {"title":"up to 8 chars","badge":"up to 2","rows":[{"source":"key from Source capabilities","metric":"source metric key","station":"public ID or name, empty if missing","line":"route if applicable","direction":"listed direction if applicable","label":"up to 4 chars"}],"summary":"short review instruction","edits":[{"field":"value1","x":0,"y":8,"scale":1,"color":12345}]}. Up to four rows. Optional preset: rows, columns, classic. All layout edits optional. Use any mix, number, ordering, or repeated source. Preserve existing rows and saved references when adding; Copy each existing configured Muni row exactly, including its numeric "saved" property. For example {"source":"muni","metric":"arrivals","saved":1,"label":"EAST"}. For a missing station, leave station empty or pass the ambiguous name. The form asks the user using the directory. When the service is known, always return rows immediately even if the station or line is missing. The station picker handles those questions. A new subway board at one station defaults to a northbound and a southbound row unless the user specifies a direction. Never invent an ID or choose an arbitrary station, route, direction or metric. For unclear intent (e.g. unspecified city/service), or more rows than fit, ask ONE short question via {"question":"..."} and wait. Fields are badge,title,labelN,valueN,followN, x0..63 y0..31 scale0..2 RGB integer. Source capabilities: ' +
    JSON.stringify(sources) +
    " Current board: " +
    JSON.stringify({
      rows: inferredRows(),
      title: values.title,
      badge: values.badge,
      fields,
    }) +
    " Previous clarifications: " +
    JSON.stringify(conversation) +
    " Request or answer: " +
    request
  );
}

el("request").addEventListener("keydown", (event) => {
  if (
    event.key !== "Tab" ||
    event.shiftKey ||
    event.ctrlKey ||
    event.altKey ||
    event.metaKey ||
    event.isComposing
  )
    return;
  const input = event.currentTarget;
  const { value, placeholder, selectionStart, selectionEnd } = input;
  if (selectionStart !== value.length || selectionEnd !== value.length) return;
  if (
    value.length >= placeholder.length ||
    !placeholder.toLowerCase().startsWith(value.toLowerCase())
  )
    return;
  event.preventDefault();
  input.setRangeText(
    placeholder.slice(value.length),
    selectionEnd,
    selectionEnd,
    "end",
  );
  input.dispatchEvent(new Event("input", { bubbles: true }));
});

function parseReply(text) {
  return JSON.parse(
    text
      .trim()
      .replace(/^\x60\x60\x60(?:json)?\s*/i, "")
      .replace(/\s*\x60\x60\x60$/, ""),
  );
}
el("propose").onclick = async () => {
  try {
    const input = el("request");
    if (!input.value.trim()) {
      message("Describe your board above, or choose a setup below.");
      input.focus();
      return;
    }
    if (
      location.protocol === "file:" &&
      !conversation.length &&
      input.value === defaultPrompt
    ) {
      quickBikes(true);
      return;
    }
    const prompt = instruction();
    if (location.protocol === "file:") {
      message(
        "For custom text requests, run python3 tools/layout_editor.py or use another chat below. The setup buttons work offline.",
      );
      return;
    }
    const startingState = JSON.stringify(current());
    busy = true;
    sync();
    message("");
    const res = await fetch("/proposal", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt }),
    });
    if (!(res.headers.get("content-type") || "").includes("application/json"))
      throw Error(
        "The editor could not reach Codex. Try again or choose a quick change.",
      );
    const data = await res.json();
    if (!res.ok) throw Error(data.error || "Proposal failed.");
    if (JSON.stringify(current()) !== startingState)
      throw Error(
        "The board changed while generating. Propose the edit again.",
      );
    stage(parseReply(data.text));
  } catch (e) {
    message(e.message);
  } finally {
    busy = false;
    sync();
  }
};
el("copyPrompt").onclick = async () => {
  try {
    const text = instruction();
    await navigator.clipboard.writeText(text);
    message("Copied request for your chat.");
  } catch (e) {
    message(e.message);
  }
};
el("previewReply").onclick = () => {
  try {
    stage(parseReply(el("reply").value));
  } catch (e) {
    message(e.message);
  }
};
function quick(rows, labels = {}) {
  try {
    stage({ rows, ...labels });
  } catch (error) {
    message(error.message);
  }
}
function quickBikes(add) {
  const existing = add ? inferredRows() : [];
  quick(
    [
      ...existing,
      ...[1, 2].map((i) => ({
        source: "lyft",
        metric: "ebikes",
        label: "ST" + i,
      })),
    ],
    add ? {summary:"Choose two Lyft stations. Your current readings stay on the board."} : { title: "E-BIKES", badge: "SF", preset: "columns" },
  );
}
for (const [key, spec] of Object.entries(sources))
  el("provider").add(new Option(spec.name, key));

function newReading() {
  const source = el("provider").value;
  return {source, label: "STOP", metric: Object.keys(sources[source].metrics)[0]};
}
el("addReading").onclick = () => quick([...inferredRows(), newReading()]);
el("startBoard").onclick = () => {
  const row = newReading();
  quick([row], {title: shortLabel(sources[row.source].name), badge: "", preset: "rows"});
};
el("bikeExample").onclick = () => quickBikes(true);
el("onlyBikes").onclick = () => quickBikes(false);
el("subExample").onclick = () =>
  quick(
    ["N", "S"].map((direction) => ({
      source: "subway",
      direction,
      label: direction,
    })),
    { title: "SUBWAY", badge: "NY", preset: "rows", summary:"Choose a station and line for northbound and southbound arrivals. This replaces the current readings." },
  );
el("discard").onclick = () => {
  const saved = baseline;
  baseline = null;
  restore(saved);
  message("Proposal discarded.");
  el("request").focus();
};
el("apply").onclick = () => {
  const design = exportDesign();
  if (!valid(design) || duplicateBikes(boardRows)) {
    message(
      "Complete each station, route, direction and label.",
    );
    return;
  }
  baseline = null;
  sync();
  try {
    localStorage.setItem(
      "n-time.final.v1",
      JSON.stringify({ design, source: el("source").value }),
    );
  } catch {}
  el("request").value = "";
  message("Layout saved in this browser.");
  el("save").click();
};
