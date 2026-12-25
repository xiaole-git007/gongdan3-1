const $ = (s) => document.querySelector(s),
  el = (id) => document.getElementById(id);
const [
  online,
  sub,
  actions,
  version,
  upload,
  file,
  run,
  msg,
  cal,
  setup,
  geometry,
  preview,
  params,
  workspace,
  orig,
  marked,
  full,
  stage,
  frame,
  img,
  box,
  loading,
  sid,
  size,
  details,
  save,
  strip,
  count,
  prev,
  next,
  thumbs,
  extra,
  reports,
  records,
] =
  "online sub actions version upload file run msg cal setup geometry preview params workspace orig marked full stage frame image box loading sid size details save strip count prev next thumbs extra reports records"
    .split(" ")
    .map(el);
const paths = [
  "M5 5H19V19H5Z M9 9H15V15H9Z M9 2V5M15 2V5M9 19V22M15 19V22M2 9H5M2 15H5M19 9H22M19 15H22",
  "M3 8V3H8M16 3H21V8M3 16V21H8M16 21H21V16M2 12H7L10 8L14 16L17 12H22",
  "M12 2L21 7V17L12 22L3 17V7Z M3 7L12 12L21 7M12 12V22",
  "M2 16L16 2L22 8L8 22Z M6 12L9 15M10 8L13 11M14 4L17 7",
  "M3 3V21H22M8 16V11M13 16V5M18 16V8",
  "M3 12A9 9 0 1 0 6 5L3 8M3 3V8H8M12 7V12L16 14",
  "M12 16V3M7 8L12 3L17 8M4 14V20H20V14",
  "M6 4L20 12L6 20Z",
];
const icon = (i) =>
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="' +
  paths[i] +
  '"/></svg>';
let all = [],
  list = [],
  d,
  page = 0,
  current,
  raw,
  result,
  cid = localStorage.cid || "",
  seq = 0,
  corrected = false;
const ids = ["D01", "D02", "D03", "MEASURE"],
  titles = ["PCB 缺陷检测", "未知异常检测", "铸件外观分类", "精密尺寸测量"],
  desc = [
    "D01　/　DeepPCB　·　YOLO11n 六类缺陷定位",
    "D02　/　MVTec AD　·　PatchCore 螺丝异常定位",
    "D03　/　Casting　·　ResNet 铸件二分类",
    "相机标定　/　亚像素边缘定位　·　单位 mm",
  ];
const names = {
  open: "开路",
  short: "短路",
  mousebite: "鼠咬",
  spur: "毛刺",
  copper: "多余铜",
  "pin-hole": "针孔",
};
const pct = (x) => (100 * x).toFixed(2) + "%",
  esc = (x) =>
    String(x)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
function error(e) {
  msg.textContent = e.message || e;
  msg.hidden = !e;
}
async function api(url, data) {
  let r = await fetch(
    "/api/" + url,
    data ? { method: "POST", body: data } : {},
  );
  let x = await r.json();
  if (!r.ok)
    throw Error(
      typeof x.detail === "string" ? x.detail : "参数不完整，请检查输入",
    );
  return x;
}
function tab(node, title, hint, other = false) {
  seq++;
  loading.hidden = true;
  run.disabled = false;
  error("");
  document
    .querySelectorAll("aside button")
    .forEach((b) => b.classList.toggle("on", b === node));
  $("h1").textContent = title;
  sub.textContent = hint;
  actions.hidden = workspace.hidden = other;
  extra.hidden = !other;
  cal.hidden = true;
}
function task(i, id) {
  tab($("nav").children[i], titles[i], desc[i]);
  d = ids[i];
  list = all.filter((x) => x.startsWith(d));
  let m = i === 3;
  cal.hidden = !m;
  version.hidden = strip.hidden = m;
  el("strict").hidden = i !== 0;
  if (i !== 0 && version.value === "strict") version.value = "true";
  file.value = "";
  page = Math.floor(Math.max(0, list.indexOf(id)) / 10);
  select(id || list[0]);
  if (m && cid) params.textContent = "已加载标定 " + cid;
}
titles.forEach((t, i) => {
  let b = document.createElement("button");
  b.innerHTML = icon(i) + t;
  b.onclick = () => task(i);
  $("nav").append(b);
});
[reports, records, upload, run].forEach(
  (b, i) => (b.innerHTML = icon(i + 4) + b.innerHTML),
);
function gallery() {
  thumbs.innerHTML = "";
  count.textContent =
    page * 10 +
    1 +
    " – " +
    Math.min(list.length, page * 10 + 10) +
    " / " +
    list.length;
  prev.disabled = !page;
  next.disabled = (page + 1) * 10 >= list.length;
  list.slice(page * 10, page * 10 + 10).forEach((id) => {
    let b = document.createElement("button");
    b.title = id;
    b.innerHTML = '<img alt="' + id + '" src="/api/image/' + id + '">';
    b.classList.toggle("on", id === current);
    b.onclick = () => {
      file.value = "";
      select(id);
    };
    thumbs.append(b);
  });
}
function select(id) {
  seq++;
  if (!id?.startsWith("object_")) {
    el("standard").value = "";
    el("demoInfo").textContent = "";
    setup.hidden = false;
    geometry.style.gridColumn = "";
    geometry.elements.reference.readOnly = false;
    geometry.elements.source.readOnly = false;
    if (current?.startsWith("object_")) geometry.reset();
  }
  current = id;
  raw = id
    ? "/api/image/" + id
    : file.files.length
      ? URL.createObjectURL(file.files[0])
      : "";
  result = null;
  corrected = false;
  box.hidden = true;
  save.disabled = true;
  error("");
  loading.hidden = true;
  run.disabled = false;
  sid.textContent = id || file.files[0]?.name || "请上传测量图";
  size.textContent = "";
  details.innerHTML = "<p>等待检测</p>";
  if (raw) show(false);
  else img.removeAttribute("src");
  if (d !== "MEASURE") {
    gallery();
    if (raw) inspect();
  } else geometry.elements.roi.value = "";
}
function show(annotated) {
  img.src = annotated && result ? result.inspection_result.visualization : raw;
  orig.classList.toggle("on", !annotated);
  marked.classList.toggle("on", annotated);
  box.hidden = true;
  corrected = false;
}
orig.onclick = () => show(false);
marked.onclick = () => result && show(true);
img.onload = () =>
  (size.textContent = img.naturalWidth + " × " + img.naturalHeight + " px");
full.onclick = () => stage.requestFullscreen();
upload.onclick = () => file.click();
file.onchange = () => file.files.length && select();
prev.onclick = () => {
  page--;
  gallery();
};
next.onclick = () => {
  page++;
  gallery();
};
function form() {
  let f = d === "MEASURE" ? new FormData(geometry) : new FormData();
  if (file.files.length) f.set("file", file.files[0]);
  if (current) f.set("sample_id", current);
  f.set("dataset_id", d);
  f.set("optimized", version.value !== "false");
  f.set("strict", version.value === "strict");
  f.set("cid", cid);
  return f;
}
async function inspect() {
  let n = ++seq;
  error("");
  loading.hidden = false;
  run.disabled = true;
  save.disabled = true;
  result = null;
  details.innerHTML = "";
  try {
    let x = await api("inspect", form());
    if (n !== seq) return;
    let log = JSON.parse(localStorage.log || "[]");
    log.unshift(x);
    localStorage.log = JSON.stringify(log.slice(0, 60));
    render(x);
  } catch (e) {
    if (n === seq) error(e);
  } finally {
    if (n === seq) {
      loading.hidden = true;
      run.disabled = false;
    }
  }
}
run.onclick = version.onchange = inspect;
function render(x) {
  result = x;
  save.disabled = false;
  show(true);
  let r = x.inspection_result,
    ng = r.status === "NG";
  let metric =
    r.anomaly_score != null
      ? ["异常分数", r.anomaly_score.toFixed(4)]
      : r.confidence != null
        ? ["分类置信度", pct(r.confidence)]
        : r.measurements.length
          ? ["实测值", r.measurements[0].measured_mm.toFixed(4) + " mm"]
          : ["缺陷数量", r.defects.length + " 处"];
  details.innerHTML =
    '<div class="verdict ' +
    r.status +
    '"><strong>' +
    r.status +
    "</strong>" +
    (x.model_version === "patch-screen-v2"
      ? (ng ? "初筛疑似 · 请复核" : "低于初筛线")
      : r.measurements.some(m => m.manual_review) ? "接近公差边界 · 请复测"
      : ng ? "检测不合格" : "检测合格") +
    '</div><div class="stats"><div><small>' +
    metric[0] +
    "</small><b>" +
    metric[1] +
    "</b></div><div><small>检测耗时</small><b>" +
    x.elapsed_ms +
    " ms</b></div></div>" +
    (r.defects.length
      ? "<table><tr><th>编号</th><th>缺陷类别</th><th>置信度</th></tr>" +
        r.defects
          .map(
            (b, i) =>
              '<tr title="' +
              b.bbox.map(Math.round).join(", ") +
              '"><td>' +
              String(i + 1).padStart(2, "0") +
              "</td><td>" +
              names[b.class_name] +
              '</td><td><i><em style="width:' +
              pct(b.confidence) +
              '"></em></i>' +
              pct(b.confidence) +
              "</td></tr>",
          )
          .join("") +
        "</table>"
      : "") +
    (r.explanation
      ? "<p>" +
        r.explanation +
        '</p><a target="_blank" href="' +
        r.heatmap +
        '">查看热力图 ↗</a>'
      : "") +
    (r.threshold != null
      ? "<p>判定阈值　" + r.threshold.toFixed(4) + "</p>"
      : "") +
    r.measurements
      .map(
        (m) =>
          "<p>标定误差参考 " + m.calibration_proxy_mm?.toFixed(4) + " mm</p><p>真值 " +
          m.reference_mm +
          " mm　范围 " +
          m.tolerance_min_mm +
          " – " +
          m.tolerance_max_mm +
          " mm</p><p>绝对误差 " +
          m.absolute_error_mm.toFixed(4) +
          " mm</p><p>相对误差 " +
          m.relative_error_pct.toFixed(3) +
          "%　超差 " +
          m.over_limit_mm.toFixed(4) +
          " mm</p>",
      )
      .join("") +
    "<details><summary>查看坐标与结构化结果</summary><pre>" +
    esc(JSON.stringify(x, null, 2)) +
    "</pre></details>";
}
save.onclick = () => {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }),
  );
  a.download = "inspection.json";
  a.click();
  URL.revokeObjectURL(a.href);
};
setup.onsubmit = async (e) => {
  e.preventDefault();
  error("");
  params.textContent = "标定中…";
  try {
    let c = await api("calibrate", new FormData(setup));
    cid = localStorage.cid = c.calibration_id;
    params.textContent = JSON.stringify(c, null, 2);
    geometry.elements.roi.value = "";
  } catch (e) {
    params.textContent = "";
    error(e);
  }
};
preview.onclick = async () => {
  error("");
  try {
    let x = await api("preview", form());
    img.src = x.url;
    corrected = true;
    box.hidden = true;
  } catch (e) {
    error(e);
  }
};
let start;
function xy(e) {
  let r = img.getBoundingClientRect();
  return [
    Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)),
    Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)),
  ];
}
img.onpointerdown = (e) => {
  if (corrected) {
    start = xy(e);
    img.setPointerCapture(e.pointerId);
  }
};
img.onpointermove = (e) => {
  if (!start) return;
  let [x, y] = xy(e),
    [a, b] = start,
    v = [Math.min(x, a), Math.min(y, b), Math.abs(x - a), Math.abs(y - b)];
  box.hidden = false;
  ["left", "top", "width", "height"].forEach(
    (k, i) => (box.style[k] = pct(v[i])),
  );
  geometry.elements.roi.value = v
    .map((u, i) =>
      Math.round(u * (i % 2 ? img.naturalHeight : img.naturalWidth)),
    )
    .join(",");
};
img.onpointerup = img.onpointercancel = () => (start = null);
reports.onclick = async () => {
  tab(
    reports,
    "模型对比",
    "同一冻结集 · 459 张样本　/　点击误判编号复核增强模型",
    true,
  );
  let data = await api("report");
  extra.innerHTML = Object.entries(data)
    .map(
      ([k, [a, b]], i) =>
        '<div class="card"><h3>' +
        titles[i] +
        "　<small>" +
        a.n +
        " 张</small></h3><table><tr><th>指标</th><th>工单 02</th><th>增强版</th></tr>" +
        Object.keys(a.metrics)
          .map(
            (key) =>
              "<tr><td>" +
              key +
              "</td>" +
              [a, b]
                .map(
                  (z) =>
                    "<td>" +
                    (key === "matrix"
                      ? JSON.stringify(z.metrics[key])
                      : Number.isInteger(a.metrics[key]) &&
                          Number.isInteger(b.metrics[key])
                        ? z.metrics[key]
                        : pct(z.metrics[key])) +
                    "</td>",
                )
                .join("") +
              "</tr>",
          )
          .join("") +
        "</table><p>" +
        [
          "小目标面积小于 1,024 px²。模板误报率仍高，需人工复核。",
          "矩阵按真实行、预测列排列，顺序为 OK、NG。热图是异常响应。",
          "矩阵按真实行、预测列排列，顺序为 OK、NG。仅代表当前抽样。",
        ][i] +
        "</p><details><summary>误判与定位偏差 · " +
        b.bad.length +
        "</summary>" +
        b.bad
          .map(
            (z) =>
              '<button data-id="' +
              z.id +
              '">' +
              z.id +
              " " +
              z.reason +
              "</button>",
          )
          .join("") +
        "</details></div>",
    )
    .join("");
  extra.querySelectorAll("button").forEach(
    (b) =>
      (b.onclick = () => {
        version.value = "true";
        task(ids.indexOf(b.dataset.id.slice(0, 3)), b.dataset.id);
      }),
  );
};
records.onclick = () => {
  tab(records, "检测记录", "本浏览器最近 60 次检测 · 最新在前", true);
  let rows = JSON.parse(localStorage.log || "[]");
  extra.innerHTML =
    '<div class="card"><table><tr><th>样本</th><th>版本</th><th>判定</th><th>留档</th></tr>' +
    rows
      .map(
        (x) =>
          "<tr><td>" +
          esc(x.sample_id) +
          "</td><td>" +
          esc(x.model_version) +
          "</td><td>" +
          esc(x.inspection_result.status) +
          '</td><td><a target="_blank" href="' +
          x.inspection_result.visualization +
          '">图像</a>　<a target="_blank" href="' +
          x.inspection_result.visualization.replace(".png", ".json") +
          '">JSON</a></td></tr>',
      )
      .join("") +
    "</table></div>";
};
api("samples")
  .then((x) => {
    all = x;
    online.textContent = "服务在线";
    task(0);
  })
  .catch(error);

const training = document.createElement("button");
training.innerHTML =
  icon(4).replace(
    "M3 3V21H22M8 16V11M13 16V5M18 16V8",
    "M3 3V21H22M6 16L11 10L15 13L22 5",
  ) + "训练结果";
records.before(training);
async function trainState() {
  const data = await api("training");
  el("strict").disabled = !data.ready;
  return data;
}
function curve(rows, key, title, color) {
  if (!rows.length) return "";
  const values = rows.map((r) => r[key]),
    max = Math.max(1, ...values);
  const points = values.map((v, i) => [
    45 + (i * 440) / Math.max(1, values.length - 1),
    165 - (140 * v) / max,
  ]);
  return (
    '<div class="card"><h3>' +
    title +
    "　<small>最后一轮 " +
    values.at(-1).toFixed(4) +
    '</small></h3><svg viewBox="0 0 510 200" style="width:100%">' +
    [0, 0.25, 0.5, 0.75, 1]
      .map(
        (f) =>
          '<path stroke="#e7ecf5" d="M45 ' +
          (165 - 140 * f) +
          'h440"/><text x="1" y="' +
          (169 - 140 * f) +
          '" fill="#76849d" font-size="12">' +
          (max * f).toFixed(2) +
          "</text>",
      )
      .join("") +
    '<polyline stroke="' +
    color +
    '" stroke-width="2.5" fill="none" points="' +
    points.map((p) => p.join(",")).join(" ") +
    '"/>' +
    points
      .map(
        ([x, y], i) =>
          '<circle cx="' +
          x +
          '" cy="' +
          y +
          '" r="3.5" fill="' +
          color +
          '"><title>第 ' +
          (i + 1) +
          " 轮 · " +
          values[i] +
          '</title></circle><text x="' +
          x +
          '" text-anchor="middle" y="187" fill="#7586a1" font-size="11">' +
          (i + 1) +
          "</text>",
      )
      .join("") +
    "</svg></div>"
  );
}
training.onclick = async () => {
  tab(
    training,
    "训练结果",
    "D01　/　YOLO11n　·　独立来源分组　·　验证集曲线",
    true,
  );
  let n = seq;
  async function refresh() {
    const { epochs, ready, report } = await trainState();
    if (n !== seq) return;
    let best = epochs.reduce((v, r) => Math.max(v, r["metrics/mAP50(B)"]), 0);
    extra.innerHTML =
      '<div class="card"><h3>PCB 分组重训　<small>' +
      (ready ? "已生成模型" : "权重尚未就绪") +
      '</small></h3><div class="stats"><div><small>已记录轮数</small><b>' +
      epochs.length +
      " / 16</b></div><div><small>最高验证 mAP50</small><b>" +
      pct(best) +
      "</b></div><div><small>累计训练时间</small><b>" +
      Math.round(epochs.at(-1)?.time || 0) +
      " s</b></div></div><p>789 张训练原图 · 211 张验证图 · 稀有类过采样 · 640 px · AdamW</p>" +
      (report
        ? "<p>独立黄金集 140 张　mAP50 " +
          pct(report.metrics.mAP50) +
          "　召回率 " +
          pct(report.metrics.recall) +
          "　小目标召回率 " +
          pct(report.metrics.small_recall) +
          "　模板误报率 " +
          pct(report.metrics.template_FPR) +
          "</p>"
        : "") +
      '</div><div class="curves">' +
      curve(epochs, "metrics/mAP50(B)", "验证 mAP50", "#215ee8") +
      curve(epochs, "train/box_loss", "训练框损失", "#009a83") +
      "</div>" +
      '<div class="card"><h3>逐轮记录</h3><table><tr><th>轮次</th><th>框损失</th><th>分类损失</th><th>精确率</th><th>召回率</th><th>mAP50</th><th>mAP50–95</th></tr>' +
      epochs
        .slice()
        .reverse()
        .map(
          (r) =>
            "<tr><td>" +
            r.epoch +
            "</td><td>" +
            r["train/box_loss"] +
            "</td><td>" +
            r["train/cls_loss"] +
            "</td>" +
            ["precision", "recall", "mAP50", "mAP50-95"]
              .map((k) => "<td>" + pct(r["metrics/" + k + "(B)"]) + "</td>")
              .join("") +
            "</tr>",
        )
        .join("") +
      "</table></div>";
    if (!report)
      setTimeout(() => {
        if (n === seq) refresh();
      }, 10000);
  }
  refresh().catch(error);
};
trainState().catch(error);

api("standards")
  .then(({ camera, rows }) => {
    const choose = el("standard");
    const labels = {
      id_card: "卡片",
      phone: "手机",
      book: "书本",
      notebook: "笔记本",
    };
    rows.forEach((r, i) =>
      choose.add(
        new Option(
          labels[r.object_name] +
            " " +
            (i % 2 ? "B" : "A") +
            " · " +
            r.actual_width_mm +
            " mm",
          r.filename,
        ),
      ),
    );
    choose.onchange = () => {
      file.value = "";
      const row = rows.find((x) => x.filename === choose.value);
      select(row?.filename);
      if (!row) return;
      setup.hidden = true;
      geometry.style.gridColumn = "1/-1";
      const f = geometry.elements,
        ref = Number(row.actual_width_mm);
      f.roi.value = row.roi.join(",");
      f.reference.value = ref;
      f.reference.readOnly = true;
      f.source.value = "公开参考尺寸 · 未认证";
      f.source.readOnly = true;
      f.low.value = (ref - 0.1).toFixed(2);
      f.high.value = (ref + 0.1).toFixed(2);
      f.item.value = "length";
      f.dark.value = "true";
      el("demoInfo").textContent =
        "9 × 6 内角点，格边 25 mm，6 张标定图，重投影 RMS " +
        camera.rms_px.toFixed(3) +
        " px。示例标定仅适用于该组照片。";
      inspect();
    };
  })
  .catch(error);
