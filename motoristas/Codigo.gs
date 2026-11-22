// ============================================================
//  3R MATERIAIS - Controle de entrega dos motoristas
//  Fotos:    ARQUIVOS / Automação / Entregas Motoristas - Fotos /
//            2026 / 2026-11 Novembro / 2026-11-22 - Cliente - NF 123 /
//  Planilha: "Entregas Motoristas 3R" (uma aba por mes: 2026-11, 2026-12...)
// ============================================================

const FUSO           = "America/Cuiaba";
const PASTA_RAIZ     = "ARQUIVOS";
const PASTA_INTERMED = "Automação";
const PASTA_FOTOS    = "Entregas Motoristas - Fotos";
const NOME_PLANILHA  = "Entregas Motoristas 3R";
const MESES = ["Janeiro","Fevereiro","Março","Abril","Maio","Junho",
               "Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"];

// Recebe o formulario
function doPost(e) {
  const cache = CacheService.getScriptCache();
  let id = "";
  const lock = LockService.getScriptLock();
  try {
    const d = JSON.parse(e.postData.contents);
    id = String(d.id || "");
    lock.waitLock(120000);

    // Reenvio do mesmo registro (sinal ruim): nao grava duas vezes
    if (id && cache.get("r_" + id) === "ok") return resposta({ status: "ok" });

    const agora      = new Date();
    const motorista  = limpar(d.motorista);
    const cliente    = limpar(d.cliente);
    const nota       = limpar(d.nota);
    const observacao = limpar(d.observacao);
    const fotos      = d.fotos || [];

    if (!cliente || !nota)  throw new Error("Cliente e nota sao obrigatorios.");

    // Fotos sao opcionais: sem foto, registra so a linha na planilha
    const pasta = fotos.length ? pastaDaEntrega(agora, cliente, nota) : null;
    const links = pasta ? salvarFotos(pasta, fotos) : [];
    registrar(agora, motorista, cliente, nota, observacao, pasta, links);

    if (id) cache.put("r_" + id, "ok", 21600);
    return resposta({ status: "ok" });
  } catch (err) {
    if (id) cache.put("r_" + id, "erro: " + err.message, 21600);
    return resposta({ status: "erro", msg: err.message });
  } finally {
    try { lock.releaseLock(); } catch (x) {}
  }
}

// Confirmacao: o formulario pergunta se o registro foi mesmo gravado
function doGet(e) {
  const p = (e && e.parameter) || {};
  if (p.confirma) {
    const status = CacheService.getScriptCache().get("r_" + p.confirma) || "pendente";
    const cb = /^[A-Za-z0-9_]+$/.test(p.callback || "") ? p.callback : "cb";
    return ContentService
      .createTextOutput(cb + "(" + JSON.stringify({ status: status }) + ")")
      .setMimeType(ContentService.MimeType.JAVASCRIPT);
  }
  return resposta({ status: "ok", msg: "3R Motoristas ativo" });
}

// Rode esta funcao uma vez pelo editor (Executar) para autorizar e criar as pastas
function configurar() {
  const pasta = pastaDoMes(new Date());
  const plan  = planilha();
  Logger.log("Pasta do mes: " + pasta.getUrl());
  Logger.log("Planilha: " + plan.getUrl());
}

// ---------------- Drive ----------------
function pastaBase() {
  const raiz  = subpasta(null, PASTA_RAIZ);
  const inter = subpasta(raiz, PASTA_INTERMED);
  return subpasta(inter, PASTA_FOTOS);
}

function pastaDoMes(data) {
  const ano = Utilities.formatDate(data, FUSO, "yyyy");
  const mes = Utilities.formatDate(data, FUSO, "MM");
  const pastaAno = subpasta(pastaBase(), ano);
  return subpasta(pastaAno, ano + "-" + mes + " " + MESES[Number(mes) - 1]);
}

function pastaDaEntrega(data, cliente, nota) {
  const dia  = Utilities.formatDate(data, FUSO, "yyyy-MM-dd");
  const nome = (dia + " - " + cliente + " - NF " + nota).replace(/[\/\\]/g, "-");
  return subpasta(pastaDoMes(data), nome);
}

function subpasta(pai, nome) {
  const it = pai ? pai.getFoldersByName(nome) : DriveApp.getRootFolder().getFoldersByName(nome);
  if (it.hasNext()) return it.next();
  return pai ? pai.createFolder(nome) : DriveApp.getRootFolder().createFolder(nome);
}

function salvarFotos(pasta, fotos) {
  const hora = Utilities.formatDate(new Date(), FUSO, "HHmmss");
  return fotos.map(function (b64, i) {
    const partes = String(b64).split(",");
    const mime   = (partes[0].match(/:(.*?);/) || [])[1] || "image/jpeg";
    const ext    = mime === "image/png" ? ".png" : ".jpg";
    const blob   = Utilities.newBlob(Utilities.base64Decode(partes[1]), mime,
                                     "foto_" + hora + "_" + (i + 1) + ext);
    return pasta.createFile(blob).getUrl();
  });
}

// ---------------- Planilha ----------------
function planilha() {
  const base = pastaBase();
  const it = base.getFilesByName(NOME_PLANILHA);
  if (it.hasNext()) return SpreadsheetApp.open(it.next());
  const nova = SpreadsheetApp.create(NOME_PLANILHA);
  DriveApp.getFileById(nova.getId()).moveTo(base);
  return nova;
}

function registrar(data, motorista, cliente, nota, observacao, pasta, links) {
  const plan    = planilha();
  const nomeAba = Utilities.formatDate(data, FUSO, "yyyy-MM");
  let aba = plan.getSheetByName(nomeAba);
  if (!aba) {
    aba = plan.insertSheet(nomeAba, 0);
    aba.appendRow(["Data/Hora", "Motorista", "Cliente", "Nota / Pedido",
                   "Observação", "Qtd fotos", "Pasta", "Fotos"]);
    aba.getRange(1, 1, 1, 8).setBackground("#000080").setFontColor("#ffffff").setFontWeight("bold");
    aba.setFrozenRows(1);
    const vazia = plan.getSheetByName("Página1") || plan.getSheetByName("Sheet1");
    if (vazia && vazia.getLastRow() === 0 && plan.getSheets().length > 1) plan.deleteSheet(vazia);
  }
  // Apostrofo na frente: nada digitado no formulario vira formula na planilha
  aba.appendRow([
    Utilities.formatDate(data, FUSO, "dd/MM/yyyy HH:mm"),
    "'" + motorista, "'" + cliente, "'" + nota, "'" + observacao,
    links.length, pasta ? pasta.getUrl() : "", links.join(" | ")
  ]);
}

// ---------------- Util ----------------
function limpar(v) { return String(v == null ? "" : v).trim().substring(0, 500); }

function resposta(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
