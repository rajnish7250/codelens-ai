const $ = id => document.getElementById(id);
let repo = "", previous = "", busy = false;
function add(parent, tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}
async function run(path, body, done) {
  if (busy) return;
  busy = true;
  document.querySelectorAll("button").forEach(b => b.disabled = true);
  $("status").textContent = "Working…";
  const start = performance.now();
  try {
    const res = await fetch("/api/" + path, {method:"POST", body, headers: path === "ask" ? {"Content-Type":"application/json"} : {}});
    const data = await res.json();
    if (!res.ok) throw Error((typeof data.detail === "string" ? data.detail : "Check input") + " · " + res.headers.get("X-Request-ID"));
    done(data);
    $("status").textContent = (data.mode || (data.cached ? "Index reused" : "Indexed")) + " · " + Math.round(performance.now()-start) + " ms";
  } catch (error) {
    $("status").textContent = error.message;
  } finally {
    busy = false;
    document.querySelectorAll("button").forEach(b => b.disabled = false);
  }
}
function reset() {
  previous = "";
  $("messages").replaceChildren();
  $("intro").hidden = false;
}
function load(kind, body) {
  run("index/" + kind, body, data => {
    reset();
    repo = data.repo;
    $("stats").textContent = data.files.length + " files · " + data.chunks + " chunks";
    $("files").replaceChildren();
    data.files.forEach(path => add($("files"), "div", path));
    $("q").focus();
  });
}
$("clear").onclick = reset;
$("sample").onclick = () => load("sample");
$("git").onclick = () => load("github", $("url").value);
$("upload").onclick = () => $("file").click();
$("file").onchange = e => {
  const file = e.target.files[0];
  if (file) load("zip", file);
  e.target.value = "";
};
document.querySelectorAll("#ideas button").forEach(b => b.onclick = () => {
  $("q").value = b.textContent;
  document.querySelector("form").requestSubmit();
});
document.querySelector("form").onsubmit = e => {
  e.preventDefault();
  if (!repo) return $("status").textContent = "Load a repository first";
  const question = $("q").value.trim();
  if (!question) return;
  run("ask", JSON.stringify({repo, question, previous, generate:$("ai").checked}), data => {
    previous = question;
    $("q").value = "";
    $("intro").hidden = true;
    const card = add($("messages"), "article", "");
    add(card, "small", data.mode.toUpperCase());
    add(card, "h3", question);
    add(card, "div", data.answer);
    data.sources.forEach(s => {
      const panel = add(card, "details", "");
      add(panel, "summary", s.path + " · L" + s.start + "–" + s.end);
      add(panel, "pre", s.code.split("\n").map((line,i) => (s.start+i)+"  "+line).join("\n"));
    });
    card.scrollIntoView({block:"start"});
  });
};
fetch("/api/health").then(r => r.json()).then(data => {
  $("ai").disabled = !data.groq;
  $("status").textContent = data.groq ? "Groq available" : "Local search · no key configured";
}).catch(() => $("status").textContent = "Server unavailable");
