// Tìm đoạn trích trong nguyên văn để tô sáng, theo cùng cách so khớp của máy chủ (src/verify.ts):
// bỏ khác biệt khoảng trắng, hoa/thường, vạch bảng; "..." và "; " ngăn các đoạn phải xuất hiện đúng thứ tự.
const ELLIPSIS = /\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…|;\s+)\s*/;
const BLANK = /[\s‖|]/;

// chuỗi dạng so khớp, kèm vị trí gốc của từng ký tự
export function fold(text) {
  let s = "";
  const at = [];
  let space = -1;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (BLANK.test(c)) { if (s && space < 0) space = i; continue; }
    if (space >= 0) { s += " "; at.push(space); space = -1; }
    const low = c.toLowerCase();
    s += low.length === 1 ? low : c;
    at.push(i);
  }
  return { s, at };
}

export const segments = (quote) => quote.normalize("NFC").split(ELLIPSIS).map((p) => fold(p).s.replace(/^[ ;.,]+|[ ;.,]+$/g, "")).filter((p) => p.length >= 8);

// text phải ở dạng NFC. Trả về [[đầu, cuối), ...] trong text, hoặc null nếu không thấy đủ các đoạn.
export function findQuote(folded, quote, from = 0) {
  const out = [];
  let pos = folded.at.findIndex((i) => i >= from);
  if (pos < 0) return null;
  for (const seg of segments(quote)) {
    const i = folded.s.indexOf(seg, pos);
    if (i < 0) return null;
    out.push([folded.at[i], folded.at[i + seg.length - 1] + 1]);
    pos = i + seg.length;
  }
  return out.length ? out : null;
}

// --- tô trên DOM (bản dựng giống Word): gom chữ của các nút, ranh giới đoạn/ô bảng coi như xuống dòng
const BLOCK = /^(P|DIV|TD|TH|TR|LI|TABLE|H[1-6]|BR)$/;
export function domText(root) {
  let text = "";
  const nodes = []; // {node, start}
  const walk = (e) => {
    if (e.nodeType === 3) { nodes.push({ node: e, start: text.length }); text += e.data; return; }
    const block = BLOCK.test(e.nodeName);
    if (block) text += "\n";
    for (const c of e.childNodes) walk(c);
    if (block) text += "\n";
  };
  walk(root);
  return { text, nodes };
}

// bọc <mark> các khoảng [đầu, cuối) trên domText; làm từ cuối lên để vị trí phía trước không đổi
export function markRanges(map, ranges) {
  for (let i = map.nodes.length - 1; i >= 0; i--) {
    const { node, start } = map.nodes[i];
    const cuts = ranges.map(([x, y]) => [Math.max(x - start, 0), Math.min(y - start, node.data.length)]).filter(([x, y]) => x < y);
    for (let k = cuts.length - 1; k >= 0; k--) {
      const [x, y] = cuts[k], tail = node.splitText(x);
      tail.splitText(y - x);
      const mark = document.createElement("mark");
      tail.replaceWith(mark);
      mark.append(tail);
    }
  }
}
