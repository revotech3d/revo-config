// ---------- Languages: the panel is written in Polish, newer parts in English; every language is a dictionary in
// lang/<code>.json (shared with the machine screen) keyed by the source text. English is the default; the choice is kept
// per browser. Printed documents (reports, order sheets, labels, the test protocol) and the Mission page also load
// lang/docs-<code>.json: <script src="i18n.js" data-docs></script>. In a document "Polish / English" labels become the
// chosen language only, so the English half maps to "" there.
const LANGS=[["en","English"],["pl","Polski"],["de","Deutsch"],["fr","Français"],["es","Español"],["it","Italiano"],["cs","Čeština"]];
const LANG=(()=>{try{const v=localStorage.getItem("revo_lang");if(LANGS.some(l=>l[0]===v))return v}catch(e){}return "en"})();
// dates and numbers in the chosen language
const LOCALE={en:"en-GB",pl:"pl-PL",de:"de-DE",fr:"fr-FR",es:"es-ES",it:"it-IT",cs:"cs-CZ"}[LANG];
let I18N=null;
// exact text first; otherwise every pattern that matches is applied in turn (target language first, English after;
// a pattern the chosen language has is not applied again from English)
function tr(t){if(!I18N||!t)return t;const m=t.match(/^(\s*)([\s\S]*?)(\s*)$/),k=m[2];if(!k)return t;
  if(I18N.exact[k]!=null)return m[1]+I18N.exact[k]+m[3];
  let v=k;for(const [re,rep] of I18N.re){if(re.test(v))v=v.replace(re,rep)}return v===k?t:m[1]+v+m[3]}
// a text this script has already translated is not translated again (its mutation comes back through the observer)
function trNode(n){if(n.nodeType===3){if(n.$tr===n.nodeValue)return;const v=tr(n.nodeValue);if(v!==n.nodeValue){n.nodeValue=v;n.$tr=v}return}
  if(n.nodeType!==1||n.tagName==="SCRIPT"||n.tagName==="STYLE"||n.id==="log"||n.id==="lang")return;
  for(const a of ["placeholder","title"]){const v=n.getAttribute&&n.getAttribute(a);if(v){const t2=tr(v);if(t2!==v)n.setAttribute(a,t2)}}
  n.childNodes.forEach(trNode)}
// browser dialogs do not go through the page, so their text is translated on the way in
for(const f of ["alert","confirm","prompt"]){const o=window[f].bind(window);window[f]=(msg,...a)=>o(tr(String(msg??"")),...a)}
const I18N_READY=(async()=>{const me=document.currentScript,docs=!!(me&&me.hasAttribute("data-docs")),b=document.getElementById("lang");
  if(b){b.innerHTML=LANGS.map(([c,n])=>`<option value="${c}"${c===LANG?" selected":""}>${c.toUpperCase()} · ${n}</option>`).join("");
    b.onchange=()=>{try{localStorage.setItem("revo_lang",b.value)}catch(e){}location.reload()}}
  document.documentElement.lang=LANG;
  const get=async c=>{try{return await (await fetch(`lang/${c}.json`,{cache:"no-cache"})).json()}catch(e){return null}};
  // English underneath: a text not yet in the chosen language shows in English, never in the Polish source.
  // Polish: the source needs nothing, only the parts written in English (keyed by the English text).
  const L=[LANG==="pl"?null:"en",docs&&LANG!=="pl"?"docs-en":null,LANG==="en"?null:LANG,docs&&LANG!=="en"?"docs-"+LANG:null].filter(Boolean);
  const D=(await Promise.all(L.map(get))).filter(Boolean);if(!D.length)return;
  try{I18N={exact:Object.assign({},...D.map(d=>d.exact)),re:D.reverse().flatMap(d=>d.re||[]).filter(([p],i,A)=>A.findIndex(x=>x[0]===p)===i).map(([p,r])=>[new RegExp(p),r])};
    trNode(document.body);new MutationObserver(ms=>ms.forEach(m=>{if(m.type==="characterData")trNode(m.target);else m.addedNodes.forEach(trNode)}))
      .observe(document.body,{subtree:true,childList:true,characterData:true})}catch(e){}})();
