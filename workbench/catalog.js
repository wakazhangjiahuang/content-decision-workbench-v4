"use strict";
const $ = id => document.getElementById(id);
let catalog;

function node(tag, text, style) {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  if (style) element.className = style;
  return element;
}
function link(text, path, download = false) {
  const element = node("a", text);
  element.href = path;
  if (download) element.download = "";
  return element;
}
const rootFile = path => "../" + path.split("/").map(encodeURIComponent).join("/");
const rootRoute = path => "../" + path;
const assetRoute = id => "?asset=" + encodeURIComponent(id);

function renderLanes() {
  $("lanes").replaceChildren(...catalog.sections.map(lane => {
    const article = node("article", null, "lane");
    article.append(node("h2",lane.title));
    const list = node("ol");
    list.append(...lane.points.map(([label, detail, url]) => {
      const item = node("li");
      item.append(link(label, rootRoute(url)), node("p",detail));
      return item;
    }));
    article.append(list);
    return article;
  }));
}
function renderAssets() {
  const query = $("assetSearch").value.trim().toLowerCase(), group = $("assetGroup").value;
  const entries = catalog.entries.filter(entry => (!group || entry.category === group) && (!query ||
    [entry.id,entry.title,entry.summary,entry.category,...entry.files.flatMap(file => [file.title,file.path])].join(" ").toLowerCase().includes(query)));
  $("assetStatus").textContent = entries.length + " 项档案";
  $("assetTiles").replaceChildren(...entries.map(entry => {
    const article = node("article", null, "box tile");
    const title = node("h3");
    title.append(link(entry.title, assetRoute(entry.id)));
    article.append(node("div",entry.category,"badge"),title,node("p",entry.summary),node("small",entry.id + " · " + entry.files.length + " 个关联文件"));
    return article;
  }));
}
function renderDetail() {
  const id = new URL(location.href).searchParams.get("asset");
  const detail = $("assetDetail");
  detail.replaceChildren();
  const entry = catalog.entries.find(item => item.id === id);
  detail.hidden = !entry;
  if (!entry) {
    if (id) $("assetStatus").textContent = "该资产 ID 未找到，可在档案中检索。";
    return;
  }
  const actions = node("div",null,"actions");
  const close = node("button","隐藏详情","secondary");
  close.addEventListener("click", () => {
    const url = new URL(location.href);
    url.searchParams.delete("asset");
    history.replaceState(null,"",url);
    detail.hidden = true;
    $("assetSearch").focus();
  });
  actions.append(close);
  if (entry.id === "platform-sop") actions.append(link("进入 SOP 检索","./?tab=tab3"));
  if (entry.id === "platform-rules-2026") actions.append(link("逐平台对照","./?tab=tab3&rules=P-XHS"));
  if (entry.id === "corpus") actions.append(link("进入真实样例","./?tab=tab4"));
  if (entry.id === "GOLD-05") actions.append(link("打开金稿并载入硬查","./?tab=tab4&case=GOLD-05"));
  if (entry.id === "skill-handoff") actions.append(link("进入硬门禁交接","./?tab=tab2"));
  if (entry.id === "routing-blocks") actions.append(link("生成完整启动 Prompt","./?tab=tab1"));
  if (entry.id === "marketing-formulas") actions.append(link("进入路由匹配","./?tab=tab1"));
  detail.append(node("span",entry.id + " · " + entry.category,"badge"),node("h2",entry.title),node("p",entry.summary),actions);
  const list = node("div",null,"rows"), preview = node("div",null,"document-content");
  const image = entry.files.find(file => /\.(webp|png)$/i.test(file.path));
  if (image) {
    const media = node("figure",null,"diagram"), a = link("",rootFile(image.path)), img = node("img");
    img.src = rootFile(image.path);
    img.alt = image.title + " · " + entry.title;
    a.append(img);
    media.append(a,node("figcaption","点击查看原尺寸。"));
    preview.append(media);
  }
  for (const file of entry.files) {
    const row = node("div",null,"record");
    const controls = node("div",null,"actions");
    const ext = file.path.split(".").at(-1);
    controls.append(link(ext === "html" ? "阅读网页全文" : "下载 "+ext.toUpperCase(), rootFile(file.path), ext !== "html"));
    if (["md","json","jsonl","py"].includes(ext)) {
      const toggle = node("button","预览文件","secondary"), text = node("pre");
      text.hidden = true;
      toggle.setAttribute("aria-expanded","false");
      toggle.addEventListener("click", async () => {
        const open = text.hidden;
        text.hidden = !open;
        toggle.textContent = open ? "收起预览" : "预览文件";
        toggle.setAttribute("aria-expanded",open);
        if (open && !text.dataset.loaded) {
          text.textContent = "加载中…";
          try {
            const response = await fetch(rootFile(file.path));
            if (!response.ok) throw new Error("HTTP " + response.status);
            text.textContent = await response.text();
            text.dataset.loaded = "true";
          } catch { text.textContent = "预览暂不可用，可通过下载或 GitHub 查看源文件。"; }
        }
      });
      controls.append(toggle);
      row.append(node("strong",file.title),node("div",file.path,"muted"),controls,text);
    } else row.append(node("strong",file.title),node("div",file.path,"muted"),controls);
    controls.append(link("GitHub 源文件","https://github.com/" + catalog.repo + "/blob/main/" + file.path.split("/").map(encodeURIComponent).join("/")));
    list.append(row);
  }
  detail.append(preview,list);
}
async function init() {
  try {
    const response = await fetch("../registries/index.json?v=scope3");
    if (!response.ok) throw new Error("HTTP " + response.status);
    catalog = await response.json();
    const categories = [...new Set(catalog.entries.map(entry=>entry.category))];
    $("assetGroup").append(...categories.map(category => new Option(category,category)));
    $("assetSearch").oninput = $("assetGroup").oninput = renderAssets;
    renderLanes();
    renderAssets();
    renderDetail();
    if (!$("assetDetail").hidden) $("assetDetail").scrollIntoView();
  } catch {
    $("assetStatus").textContent = "档案索引加载失败。请重新加载页面，或从 GitHub 查看源文件。";
  }
}
init();
