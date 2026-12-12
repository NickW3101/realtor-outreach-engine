
/* realtor-outreach-engine browser engine: reverse prospecting + call sheet.
   Mirrors outreach/mls.py and outreach/callsheet.py; tests/test_js_parity.py checks they agree.
   Everything runs locally. A CSV you drop in never leaves your browser. */
(function (root) {
  "use strict";
  var INVESTOR = ["tenant", "leased", "investor", "cash only", "bank owned", "foreclos", "probate", "as-is", "as is", "rental"];
  var MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];

  function parseCSV(text) {
    var rows = [], row = [], f = "", q = false, i = 0, c;
    text = text.replace(/^\uFEFF/, "");
    for (; i < text.length; i++) {
      c = text[i];
      if (q) {
        if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; }
        else f += c;
      } else if (c === '"') q = true;
      else if (c === ",") { row.push(f); f = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        row.push(f); rows.push(row); row = []; f = "";
      } else f += c;
    }
    if (f !== "" || row.length) { row.push(f); rows.push(row); }
    var head = rows.shift() || [];
    return rows.filter(function (r) { return r.some(function (x) { return x !== ""; }); }).map(function (r) {
      var o = {}; head.forEach(function (h, j) { o[h] = r[j] === undefined ? "" : r[j]; }); return o;
    });
  }
  function clean(v) {
    if (v === undefined || v === null) return "";
    var s = String(v).replace(/\u00a0/g, " ").trim();
    return ["nan", "none", "null", "n/a", "-"].indexOf(s.toLowerCase()) >= 0 ? "" : s.replace(/\s+/g, " ");
  }
  function phoneDigits(v) {
    var d = clean(v).replace(/\D/g, "");
    if (d.length === 11 && d[0] === "1") d = d.slice(1);
    return d.length === 10 ? d : "";
  }
  function fmtPhone(d) { return d.length === 10 ? "(" + d.slice(0, 3) + ") " + d.slice(3, 6) + "-" + d.slice(6) : ""; }
  function normEmail(v) { var e = clean(v).toLowerCase(); return /^[^@\s]+@[^@\s]+\.[a-z]{2,}$/.test(e) ? e : ""; }
  function smartCase(n) {
    n = clean(n); if (!n) return "";
    if (n === n.toUpperCase() || n === n.toLowerCase()) {
      n = n.toLowerCase().split(/([\s\-'])/).map(function (p) { return /^[\s\-']$/.test(p) ? p : p.charAt(0).toUpperCase() + p.slice(1); }).join("");
      n = n.replace(/\bMc([a-z])/g, function (_, x) { return "Mc" + x.toUpperCase(); });
    }
    return n;
  }
  function parseDate(v) {
    var s = clean(v), m;
    if ((m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s))) return new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    if ((m = /^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/.exec(s))) {
      var y = +m[3]; if (y < 100) y += y < 69 ? 2000 : 1900;
      return new Date(Date.UTC(y, +m[1] - 1, +m[2]));
    }
    return null;
  }
  function parseNum(v) { var s = clean(v).replace(/[,$\s]/g, ""); return s && !isNaN(+s) ? +s : null; }
  function address(r) {
    return ["Street Number", "Street Dir Prefix", "Street Name", "Street Suffix", "Street Dir Suffix"]
      .map(function (k) { return clean(r[k]); }).filter(Boolean).join(" ");
  }
  function latest(a) {
    var best = null, bd = -Infinity;
    a.closings.forEach(function (r) { var d = parseDate(r["Close Date"]); var t = d ? d.getTime() : Date.UTC(1900, 0, 1); if (t > bd) { bd = t; best = r; } });
    return best;
  }

  function signalPresent(rem, k) {
    var start = 0;
    while (true) {
      var i = rem.indexOf(k, start);
      if (i < 0) return false;
      if (!/\b(no|not|never)\b[^.;]{0,30}$/.test(rem.slice(Math.max(0, i - 30), i))) return true;
      start = i + k.length;
    }
  }
  function prospect(rows, community, warmList) {
    if (rows.length && !rows.some(function (r) { return "Buyer Agent Full Name" in r; }))
      throw new Error("Missing required column: 'Buyer Agent Full Name'. Export the closed-sales list with the same headers as the sample file.");
    var st = { rows: rows.length, unique_closings: 0, non_mls_excluded: 0, agents: 0, tiers: {} };
    var seen = {}, uniq = [];
    rows.forEach(function (r) {
      var k = address(r).toLowerCase() + "|" + clean(r["Close Date"]) + "|" + clean(r["Buyer Agent Full Name"]).toLowerCase();
      if (seen[k]) return; seen[k] = 1; uniq.push(r);
    });
    st.unique_closings = uniq.length;
    var warm = {}; (warmList || []).forEach(function (w) { warm[w.toLowerCase()] = 1; });
    var agents = {}, order = [];
    uniq.forEach(function (r) {
      var raw = clean(r["Buyer Agent Full Name"]);
      if (!raw || /^non[-\s](mls|member)\b/.test(raw.toLowerCase())) { st.non_mls_excluded++; return; }
      var name = raw.split(" ").filter(Boolean).map(smartCase).join(" "), key = name.toLowerCase();
      if (!agents[key]) { agents[key] = { name: name, office: clean(r["Buyer Office Name"]), phone: phoneDigits(r["Buyer Agent Direct Phone"]),
        email: normEmail(r["Buyer Agent Email"]), closings: [], cash: 0, community: 0, investor_signals: [], warm: false, tier: 3 }; order.push(key); }
      var a = agents[key];
      a.closings.push(r);
      if (clean(r["Buyer Financing"]).toLowerCase().indexOf("cash") >= 0) a.cash++;
      if (community && clean(r["Subdivision Name"]).toLowerCase().indexOf(community.toLowerCase()) >= 0) a.community++;
      var rem = clean(r["Public Remarks"]).toLowerCase();
      INVESTOR.forEach(function (k) { if (signalPresent(rem, k) && a.investor_signals.indexOf(k) < 0) a.investor_signals.push(k); });
    });
    var list = order.map(function (k) {
      var a = agents[k], l = latest(a);
      a.warm = !!warm[a.name.toLowerCase()];
      a.phone = phoneDigits(l["Buyer Agent Direct Phone"]) || a.phone;
      a.email = normEmail(l["Buyer Agent Email"]) || a.email;
      a.office = clean(l["Buyer Office Name"]) || a.office;
      a.count = a.closings.length; a.latest = l; a.latestDate = parseDate(l["Close Date"]);
      a.tier = a.count >= 2 ? 1 : (a.cash || a.investor_signals.length ? 2 : 3);
      return a;
    });
    list.sort(function (x, y) {
      if (x.tier !== y.tier) return x.tier - y.tier;
      if (x.count !== y.count) return y.count - x.count;
      var dx = x.latestDate ? x.latestDate.getTime() : 0, dy = y.latestDate ? y.latestDate.getTime() : 0;
      if (dx !== dy) return dy - dx;
      return x.name < y.name ? -1 : x.name > y.name ? 1 : 0;
    });
    st.agents = list.length;
    list.forEach(function (a) { var t = "tier_" + a.tier; st.tiers[t] = (st.tiers[t] || 0) + 1; });
    return { agents: list, stats: st };
  }
  function money(v) { return v ? "$" + Math.round(v).toLocaleString("en-US") : "an undisclosed price"; }
  function why(a, community) {
    var s = "Closed " + a.count + " home" + (a.count !== 1 ? "s" : "") + " in this pull";
    if (a.community && community) s += ", " + a.community + " in " + community;
    if (a.cash) s += ", " + a.cash + " for cash";
    if (a.investor_signals.length) s += ", investor signals: " + a.investor_signals.join(", ");
    var tail = " at " + money(parseNum(a.latest["Close Price"]));
    if (a.latestDate) tail += " in " + MONTHS[a.latestDate.getUTCMonth()] + " " + a.latestDate.getUTCFullYear();
    return s + ". Most recent: " + address(a.latest) + tail + ".";
  }
  function opener(a, rep, community, offer) {
    var first = a.name.split(" ")[0];
    var repFirst = String(rep || "").trim().split(" ")[0] || "";
    var hello = (repFirst && first.toLowerCase() === repFirst.toLowerCase()) ? a.name : first;
    var when = a.latestDate ? MONTHS[a.latestDate.getUTCMonth()] + " " + a.latestDate.getUTCFullYear() : "";
    var brought = "You brought the buyer to " + address(a.latest);
    if (when) brought += " in " + when;
    return "Hi " + hello + ", this is " + rep + " at " + community + ". " + brought +
      ", so you know this area. " + offer + " Can I send you the short list?";
  }
  var api = { parseCSV: parseCSV, prospect: prospect, why: why, opener: opener, fmtPhone: fmtPhone, address: address };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Engine = api;
})(this);

