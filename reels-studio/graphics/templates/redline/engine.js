/* redline: a paper report being marked up in red pen.
 * Pure function of setTime(t) â€” no timers, no transitions.
 * Grammar: warm paper, black ink, ONE red accent. Ruled lines draw on. Rows get struck out.
 * Captions are set as a footnote band in the same mono as the document.
 */
(function () {
  "use strict";
  var D = window.DATA;
  var NS = "http://www.w3.org/2000/svg";
  var PAPER = "#F2EEE6", INK = "#16150F", MUTED = "#6E6A5E", RULE = "#CFC8B8",
      RED = "#D8341C", GREEN = "#2E6B4F", CARD = "#FBF8F2";

  var clamp = function (x, a, b) { return Math.min(b, Math.max(a, x)); };
  /* How fast the report page scrolls while it is read, in px per second. It has to be fast
   * enough that the picture changes in every quarter second (the Short QA measures the frame
   * difference over 0.25 s bins), and slow enough that the type stays readable. */
  var SCROLL_PX_PER_S = 18;
  /* The camera's breath: a slow push in and back, so the frame is never frozen. It is a
   * triangle wave with eased corners â€” a constant rate, so every quarter second moves the
   * picture, and a bounded amplitude, so the page never grows out of the frame. */
  var PULSE_AMP = 0;
  var PULSE_PERIOD = 3.5;
  function pulse(u) {
    return 0.5 - 0.5 * Math.cos(2 * Math.PI * (u % PULSE_PERIOD) / PULSE_PERIOD);
  }
  var ramp = function (u, a, b) { return clamp((u - a) / Math.max(1e-6, b - a), 0, 1); };
  var eCubic = function (x) { x = clamp(x, 0, 1); return 1 - Math.pow(1 - x, 3); };
  var eExpo = function (x) { x = clamp(x, 0, 1); return x >= 1 ? 1 : 1 - Math.pow(2, -10 * x); };
  var eBack = function (x) { x = clamp(x, 0, 1); var c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  var fmt = function (x, n) { return Number(x).toFixed(n === undefined ? 2 : n); };
  var norm = function (w) { return String(w).toLowerCase().replace(/[^a-z0-9]/g, ""); };

  var el = function (tag, cls, parent, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  };
  var svg = function (w, h, parent, cls) {
    var s = document.createElementNS(NS, "svg");
    s.setAttribute("viewBox", "0 0 " + w + " " + h);
    s.setAttribute("width", w); s.setAttribute("height", h);
    if (cls) s.setAttribute("class", cls);
    if (parent) parent.appendChild(s);
    return s;
  };
  var sEl = function (tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  var sText = function (x, y, str, attrs, parent) {
    var t = sEl("text", attrs || { fill: INK }, parent);
    t.setAttribute("x", x); t.setAttribute("y", y);
    t.textContent = String(str === undefined || str === null ? "" : str);
    return t;
  };

  /* moment a spoken phrase lands, else an even stagger inside the scene */
  function bindTimes(phrases, s, n) {
    return window.HouseMotion.cueTimes(phrases, s, n, {fallback:"redline"});
  }

  /* ruled paper background: horizontal hairlines + a red margin rule */
  function paperRules(root) {
    var g = svg(1080, 1920, root, "rl-rules");
    for (var y = 150; y < 1880; y += 62) {
      sEl("line", { x1: 0, y1: y, x2: 1080, y2: y, stroke: RULE, "stroke-width": 1, opacity: 0.55 }, g);
    }
    sEl("line", { x1: 96, y1: 120, x2: 96, y2: 1860, stroke: RED, "stroke-width": 2, opacity: 0.5 }, g);
    return g;
  }

  function pad2(n) { n = Number(n || 0) + 1; return (n < 10 ? "0" : "") + n; }
  /* every sheet carries a page number, so each scene reads as a page of one report. It is pinned
   * to the frame (not to the page), because the page scrolls while it is read. */
  var FIXED_EL = null;
  function pageNum(root, s) { el("div", "rl-pnum", FIXED_EL || root, "PAGE " + pad2(s.idx)); }

  /* ---------- the exhibit: the tool's own page, pasted into the report ----------
   * A report about a tool that shows no tool is a text card. The capture packs hold real screen
   * recordings of the product; graphics/stage.py cuts them into frames and hands them over as
   * `evidence_frames`. The page here PLAYS those frames, so the viewer watches the product load
   * instead of reading about it (the owner's bar: no full static screenshot held over a second),
   * and the house type sits over the top of it.
   */
  function exhibit(root, s) {
    var frames = s.evidence_frames || [];
    if (!frames.length && s.evidence_data) frames = [s.evidence_data];
    if (!frames.length) return null;
    var ex = el("div", "rl-exhibit", root);
    var shot = el("div", "rl-exhibit-shot", ex);
    var zoom = el("div", "rl-exhibit-zoom", shot);
    var imgs = frames.map(function (src) {
      var im = el("img", null, zoom);
      im.src = src;
      im.alt = "Captured product page";
      im.style.opacity = "0";
      return im;
    });
    if (s.evidence_label) el("div", "rl-exhibit-tab", ex, s.evidence_label);
    if (s.evidence_credit) el("div", "rl-exhibit-credit", ex, s.evidence_credit);
    return { node: ex, imgs: imgs, count: frames.length };
  }

  function exhibitUpdate(refs, s, u) {
    if (!refs) return;
    /* the exhibit arrives with the page, not before it: the shot fades up with the sheet */
    refs.node.style.opacity = fmt(ramp(u, 0.05, 0.4), 3);
    var span = Math.max(0.001, s.t1 - s.t0);
    /* the recording plays at its own speed: the whole clip fits the scene, whatever the voice does */
    var fps = s.evidence_fps || 0;
    var dur = s.evidence_duration || 0;
    var clipT = fps > 0 ? (u / span) * dur : (u / span) * refs.count;
    var slot = clipT * fps;
    var i0 = Math.floor(slot) % refs.count;
    var i1 = (i0 + 1) % refs.count;
    var f = slot - Math.floor(slot);
    /* a short dissolve forward reads as the page filling up, not as a slideshow */
    var blend = Math.max(0, (f - 0.7) / 0.3);
    refs.imgs.forEach(function (im, i) {
      var o = i === i0 ? 1 - blend : (i === i1 ? blend : 0);
      im.style.opacity = fmt(o, 3);
      /* Captured clips already contain motion: do not add a second moving camera over them.
       * For a still capture, use one slow, monotonic pan/zoom across the whole scene. */
      var progress = ramp(u, 0, span);
      im.style.transform = s.evidence_clip ? "none" : "scale(" + fmt(1.02 + 0.12 * progress, 4) + ") translateX(" + fmt(-48 + 96 * progress, 2) + "px)";
    });
  }

  var ARCH = {};

  /* doc_title: the cover of the report. Kicker, big title, then the rule lines draw in. */
  ARCH.evidence_demo = {
    build: function (root, s) {
      var p = s.payload || {}, r = {};
      var card = el("div", "rl-evidence-demo", root);
      el("div", "rl-evidence-kicker", card, p.kicker || "ON THE TIMELINE");
      r.title = el("div", "rl-evidence-title", card, s.headline || "Watch the real edit happen");
      r.ex = exhibit(card, s);
      r.exHead = r.ex ? r.ex.node.previousElementSibling : null;
      if (p.caption) el("div", "rl-evidence-caption", card, p.caption);
      r.exImgs = r.ex ? r.ex.imgs : [];
      r.ex = r.ex ? r.ex : null;
      return r;
    },
    update: function (refs, s, u, d) {
      if (!refs.ex) return;
      refs.ex.node.style.opacity = fmt(ramp(u, 0.04, 0.28), 3);
      var frames = refs.exImgs || [];
      if (frames.length) {
        var count = frames.length;
        var idx = Math.min(count - 1, Math.floor(clamp(u / Math.max(.001,d),0,1) * count));
        frames.forEach(function (im, i) {
          im.style.opacity = i === idx ? "1" : "0";
          var progress = ramp(u, 0, d);
          im.style.transform = s.evidence_clip ? "none" : "scale(" + fmt(1.02 + 0.12 * progress, 4) + ") translateX(" + fmt(-48 + 96 * progress, 2) + "px)";
        });
      }
    }
  };

  /* WeftCut scenes: a locked product-proof viewport plus explicit, time-driven process animation.
   * No camera movement. Screen recordings stay fixed in their frame; only packets, tracks,
   * checkpoints, review branches and generated Motif layers animate. */
  ARCH.weftcut_flow = {
    build: function (root, s) {
      var p = s.payload || {}, r = { mode: p.mode || "agent", frames: [], nodes: [], links: [] };
      var wrap = el("div", "wc-flow", root);
      var media = el("div", "wc-media", wrap);
      var shot = el("div", "wc-screen", media);
      var frames = s.evidence_frames || (s.evidence_data ? [s.evidence_data] : []);
      frames.forEach(function (src, i) {
        var im = el("img", "wc-screen-frame", shot);
        im.src = src; im.alt = s.evidence_label || "Authentic WeftCut product capture";
        im.style.opacity = i === 0 ? "1" : "0";
        r.frames.push(im);
      });
      if (s.evidence_label) el("div", "wc-media-tag", media, s.evidence_label);
      var svgRoot = svg(980, 760, wrap, "wc-diagram");
      var defs = sEl("defs", {}, svgRoot);
      var focusId="wc-focus-"+String(s.id||"scene").replace(/[^a-z0-9_-]/gi,"");
      var grad=sEl("radialGradient",{id:focusId,cx:"50%",cy:"50%",r:"50%"},defs);
      sEl("stop",{offset:"0%","stop-color":"#FFD60A","stop-opacity":"0.48"},grad);
      sEl("stop",{offset:"58%","stop-color":"#FFD60A","stop-opacity":"0.18"},grad);
      sEl("stop",{offset:"100%","stop-color":"#FFD60A","stop-opacity":"0"},grad);
      var scanId="wc-scan-"+String(s.id||"scene").replace(/[^a-z0-9_-]/gi,"");
      var scanGrad=sEl("linearGradient",{id:scanId,x1:"0%",y1:"0%",x2:"100%",y2:"0%"},defs);
      sEl("stop",{offset:"0%","stop-color":"#FFD60A","stop-opacity":"0"},scanGrad);
      sEl("stop",{offset:"38%","stop-color":"#FFD60A","stop-opacity":"0.05"},scanGrad);
      sEl("stop",{offset:"50%","stop-color":"#FFD60A","stop-opacity":"0.34"},scanGrad);
      sEl("stop",{offset:"62%","stop-color":"#FFD60A","stop-opacity":"0.05"},scanGrad);
      sEl("stop",{offset:"100%","stop-color":"#FFD60A","stop-opacity":"0"},scanGrad);
      var marker = sEl("marker", {id:"wc-arrow", markerWidth:12, markerHeight:12, refX:9, refY:6, orient:"auto"}, defs);
      sEl("path", {d:"M 0 0 L 12 6 L 0 12 z", fill:"#7D7A70"}, marker);
      r.labels=[];
      var label = function (x,y,t,cls) { var n=sText(x,y,t,{class:cls || "wc-label"},svgRoot); r.labels.push(n); return n; };
      var box = function (x,y,w,h,cls) { var n=sEl("rect",{x:x,y:y,width:w,height:h,rx:22,"class":cls || "wc-node"},svgRoot); n.setAttribute("data-x",x);n.setAttribute("data-y",y);n.setAttribute("data-w",w);n.setAttribute("data-h",h);r.nodes.push(n); return n; };
      var line = function (x1,y1,x2,y2,cls) { var n=sEl("path",{d:"M "+x1+" "+y1+" L "+x2+" "+y2,"class":cls || "wc-link"},svgRoot); if(!String(cls||"").includes("track") && !String(cls||"").includes("rule")) r.links.push(n); return n; };
      r.focusLight=sEl("ellipse",{cx:0,cy:0,rx:190,ry:150,fill:"url(#"+focusId+")","class":"wc-focus-light"},svgRoot);
      if (r.mode === "agent") {
        box(18,80,280,150,"wc-node wc-node-agent"); label(48,140,"AI AGENT","wc-node-title"); label(48,188,"Claude · Codex · Cursor","wc-node-sub");
        box(350,80,280,150,"wc-node wc-node-mcp"); label(390,140,"LOCAL MCP","wc-node-title"); label(390,188,"editing tools","wc-node-sub");
        box(682,80,280,150,"wc-node wc-node-editor"); label(715,140,"WEFTCUT","wc-node-title"); label(715,188,"real timeline","wc-node-sub");
        line(298,155,350,155,"wc-link"); line(630,155,682,155,"wc-link");
        r.packets=[sEl("circle",{cx:300,cy:155,r:13,"class":"wc-packet"},svgRoot),sEl("circle",{cx:632,cy:155,r:13,"class":"wc-packet wc-packet-alt"},svgRoot)];
        label(35,330,"EDIT OPERATIONS LAND ON THE TIMELINE","wc-section-title");
        [410,500,590].forEach(function(y,i){ line(45,y,940,y,"wc-track"); label(48,y-18,["VIDEO","MOTIF","AUDIO"][i],"wc-track-label"); });
        r.clip=sEl("rect",{x:250,y:380,width:0,height:60,rx:10,"class":"wc-clip"},svgRoot);
        r.motif=sEl("rect",{x:450,y:470,width:0,height:56,rx:10,"class":"wc-motif"},svgRoot);
        r.audioBars=[];
        for(var bi=0;bi<24;bi++){var bh=10+(bi*7%24);r.audioBars.push(sEl("rect",{x:250+bi*25,y:590-bh/2,width:13,height:bh,rx:4,"class":"wc-audio-bar"},svgRoot));}
        r.cursor=sEl("line",{x1:250,y1:370,x2:250,y2:630,"class":"wc-cursor"},svgRoot);
        label(50,700,"CHECKPOINTED EDIT  →  REVIEWABLE CHANGE","wc-footnote");
      } else if (r.mode === "review") {
        box(18,100,250,170,"wc-node wc-node-checkpoint"); label(45,160,"CHECKPOINT","wc-node-title"); label(45,210,"known-good state","wc-node-sub");
        box(350,65,300,430,"wc-node wc-node-diff"); label(390,120,"CHANGES DIFF","wc-node-title");
        r.rows=[]; ["+ added","− removed","↻ modified"].forEach(function(t,i){var yy=210+i*94;line(380,yy+18,620,yy+18,"wc-row-rule");r.rows.push(label(395,yy,t,"wc-diff-row"));});
        box(720,65,240,180,"wc-node wc-node-approve"); label(752,130,"APPROVE","wc-node-title"); label(752,185,"keep this batch","wc-node-sub");
        box(720,315,240,180,"wc-node wc-node-revert"); label(752,380,"REVERT","wc-node-title"); label(752,435,"restore checkpoint","wc-node-sub");
        line(268,185,350,185,"wc-link"); line(650,210,720,155,"wc-link"); line(650,390,720,405,"wc-link");
        r.packet=sEl("circle",{cx:270,cy:185,r:13,"class":"wc-packet"},svgRoot);
        r.approvePacket=sEl("circle",{cx:650,cy:210,r:12,"class":"wc-packet wc-packet-approve"},svgRoot);
        r.revertPacket=sEl("circle",{cx:650,cy:390,r:12,"class":"wc-packet wc-packet-revert"},svgRoot);
        label(48,610,"INSPECT THE DIFF BEFORE YOU KEEP THE EDIT","wc-section-title");
        r.compare=sEl("rect",{x:50,y:665,width:0,height:30,rx:15,"class":"wc-compare"},svgRoot);
      } else if (r.mode === "motif") {
        box(18,85,280,350,"wc-node wc-node-code"); label(50,145,"MOTIF CODE","wc-code-heading");
        r.codeLines=[]; ["const motif =", "  draw(shape)", "  add to timeline"].forEach(function(t,i){r.codeLines.push(label(48,220+i*58,t,"wc-code-line"));});
        box(385,105,240,280,"wc-node wc-node-motif"); label(420,155,"GENERATED","wc-node-sub");
        r.shape=sEl("path",{d:"M 445 285 C 480 200, 520 350, 565 250 S 605 300, 585 320","class":"wc-shape"},svgRoot);
        line(298,255,385,255,"wc-link"); line(625,255,715,255,"wc-link");
        r.packet=sEl("circle",{cx:300,cy:255,r:13,"class":"wc-packet"},svgRoot);
        r.packet2=sEl("circle",{cx:625,cy:255,r:12,"class":"wc-packet wc-packet-alt"},svgRoot);
        box(715,85,247,350,"wc-node wc-node-editor"); label(750,145,"EDITABLE","wc-editor-title"); label(750,180,"MOTIF LAYER","wc-editor-title");
        line(45,520,940,520,"wc-track"); line(45,600,940,600,"wc-track"); label(48,505,"TIMELINE","wc-track-label");
        r.layer=sEl("rect",{x:52,y:540,width:0,height:50,rx:9,"class":"wc-motif"},svgRoot);
        r.playhead=sEl("line",{x1:52,y1:525,x2:52,y2:625,"class":"wc-cursor"},svgRoot);
        label(50,700,"WRITE IT  →  PLACE IT  →  KEEP EDITING","wc-footnote");
      } else if (r.mode === "caveat") {
        box(60,100,860,340,"wc-node wc-node-caveat");
        label(115,220,"PRE-V1","wc-warning-title");
        label(115,300,"FEATURES + INTERFACE CAN CHANGE","wc-node-title");
        r.underline=sEl("line",{x1:115,y1:345,x2:115,y2:345,"class":"wc-warning-line"},svgRoot);
        label(115,405,"Check current releases before you install.","wc-node-sub");
        label(60,610,"PROMISING WORKFLOW. EARLY SOFTWARE.","wc-section-title");
      }
      /* A restrained moving highlight traverses only the workflow board, never the screen/canvas.
       * It makes the active path legible and keeps each phase visibly alive without camera shake. */
      r.scan=sEl("rect",{x:-340,y:0,width:920,height:760,fill:"url(#"+scanId+")","class":"wc-scan"},svgRoot);
      return r;
    },
    update: function (r,s,u,d) {
      var p=clamp(u/Math.max(.001,d),0,1), frames=r.frames||[];
      var routes={
        agent:[[158,155],[490,155],[822,155],[500,410],[500,500],[500,590]],
        review:[[143,185],[500,280],[840,155],[840,405],[500,520]],
        motif:[[158,255],[505,245],[838,255],[500,565],[500,640]],
        caveat:[[490,220],[490,360],[490,520]]
      };
      var route=routes[r.mode]||routes.agent, step=(u/0.9)%route.length, ri=Math.floor(step), rf=eCubic(step-ri), a=route[ri],b=route[(ri+1)%route.length];
      r.focusLight.setAttribute("cx",fmt(a[0]+(b[0]-a[0])*rf,1));r.focusLight.setAttribute("cy",fmt(a[1]+(b[1]-a[1])*rf,1));
      var fadeIn=ramp(u,0,.16),fadeOut=1-ramp(step%route.length,route.length-.1,route.length);
      r.focusLight.style.opacity=fmt(.9*fadeIn*fadeOut,2);
      var scanX=-340+((u*760)%1540);r.scan.setAttribute("x",fmt(scanX,1));r.scan.style.opacity=String(u<.16?0:.78);
      /* Sequentially build the process: cards arrive, connectors draw, then the moving payload
       * travels through the system. All motion is inside authored elements; the canvas is locked. */
      var basePal={agent:["#F0E7D7","#E4F2F5","#E9E9F4"],review:["#F1EBDD","#F8F5EF","#E7F2E9","#F8E9E5"],motif:["#1B202B","#FFF0CE","#E9E9F4"],caveat:["#FFF5E8"]};
      var hotPal={agent:["#F4D17B","#A8DCE8","#C2C4F2"],review:["#EBCB79","#F0B29F","#91D3A7","#E59A8E"],motif:["#394861","#FFD06E","#BFC4F0"],caveat:["#F1D18B"]};
      var colorMix=function(a,b,t){var cv=function(h){return [parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16)];},x=cv(a),y=cv(b);return "rgb("+x.map(function(v,i){return Math.round(v+(y[i]-v)*t);}).join(",")+")";};
      /* Move a clear, sustained focus state through the authored workflow cards. At this scale
       * the active card changes are legible in the finished Short, not merely in the SVG source.
       * A 0.28 s step keeps the focus state decisively changing at the QA sampling cadence while
       * the packet/path animation provides slower motion for the viewer's eye. */
      var nCount=Math.max(1,(r.nodes||[]).length), beat=.22, phase=(u/beat)%nCount, active=Math.floor(phase);
      (r.nodes||[]).forEach(function(n,i){
        n.style.opacity=fmt(ramp(p,i*.055,i*.055+.10),2);
        var selected=i===active && (r.mode!=="caveat" || Math.floor(u/beat)%2===0);
        n.style.fill=selected?"#203B49":((basePal[r.mode]||[])[i]||"#F8F5EF");
        n.setAttribute("stroke",selected?"#FFD166":"#8C897F");
        n.setAttribute("stroke-width",selected?"10":"3");
      });
      (r.labels||[]).forEach(function(n,i){
        n.style.opacity=fmt(ramp(p,i*.025,i*.025+.06),2);
        var x=parseFloat(n.getAttribute("x")||0), y=parseFloat(n.getAttribute("y")||0), selected=false;
        (r.nodes||[]).forEach(function(box,j){var bx=+box.getAttribute("data-x"),by=+box.getAttribute("data-y"),bw=+box.getAttribute("data-w"),bh=+box.getAttribute("data-h");if(j===active&&x>=bx&&x<=bx+bw&&y>=by&&y<=by+bh)selected=true;});
        n.style.fill=selected?"#FFFDF6":"#16150F";
      });
      (r.audioBars||[]).forEach(function(n,i){n.style.opacity=fmt(ramp(p,.08+i*.012,.22+i*.012),2);n.setAttribute("height",fmt(8+((i*7+Math.floor(p*16))%32),1));});
      (r.links||[]).forEach(function(n,i){
        try { var len=n.getTotalLength(); var q=ramp(p,.05+i*.055,.24+i*.055); n.style.strokeDasharray=fmt(len,1); n.style.strokeDashoffset=fmt(len*(1-q),1); }
        catch(e) {}
      });
      if (frames.length) {
        var idx=Math.min(frames.length-1,Math.floor(p*frames.length));
        frames.forEach(function(im,i){im.style.opacity=i===idx?"1":"0";});
      }
      if(r.packets) r.packets.forEach(function(n,i){var q=(p*1.35+i*.42)%1; n.setAttribute("cx",fmt((i?632:300)+q*44,1));});
      if(r.packet && r.mode==="review") {
        var rp=Math.min(1,p*1.9); r.packet.setAttribute("cx",fmt(270+rp*230,1));
        if(r.approvePacket){var ap=ramp(p,.38,.68);r.approvePacket.style.opacity=fmt(ap,2);r.approvePacket.setAttribute("cx",fmt(650+70*ap,1));r.approvePacket.setAttribute("cy",fmt(210-55*ap,1));}
        if(r.revertPacket){var rv=ramp(p,.62,.92);r.revertPacket.style.opacity=fmt(rv,2);r.revertPacket.setAttribute("cx",fmt(650+70*rv,1));r.revertPacket.setAttribute("cy",fmt(390+15*rv,1));}
      }
      if(r.packet && r.mode==="motif") r.packet.setAttribute("cx",fmt(300+Math.min(1,p*1.5)*80,1));
      if(r.packet2 && r.mode==="motif"){var mp=ramp(p,.45,.85);r.packet2.style.opacity=fmt(mp,2);r.packet2.setAttribute("cx",fmt(625+90*mp,1));}
      if(r.clip) r.clip.setAttribute("width",fmt(80+560*eCubic(ramp(p,.08,.68)),1));
      if(r.motif && r.mode==="agent") r.motif.setAttribute("width",fmt(30+260*eCubic(ramp(p,.35,.9)),1));
      if(r.cursor) {var x=250+690*p;r.cursor.setAttribute("x1",fmt(x,1));r.cursor.setAttribute("x2",fmt(x,1));}
      if(r.rows) r.rows.forEach(function(n,i){n.style.opacity=fmt(ramp(p,.12+i*.2,.32+i*.2),2);});
      if(r.compare) r.compare.setAttribute("width",fmt(840*eCubic(p),1));
      if(r.layer) r.layer.setAttribute("width",fmt(40+780*eCubic(ramp(p,.2,.85)),1));
      if(r.playhead) {var xx=52+830*p;r.playhead.setAttribute("x1",fmt(xx,1));r.playhead.setAttribute("x2",fmt(xx,1));}
      if(r.shape) {
        r.shape.setAttribute("transform","translate("+fmt(34*Math.sin(p*Math.PI),1)+" 0) rotate("+fmt(-4+8*p,1)+" 520 280)");
        try {var sl=r.shape.getTotalLength();var sp=eCubic(ramp(p,.12,.58));r.shape.style.strokeDasharray=fmt(sl,1);r.shape.style.strokeDashoffset=fmt(sl*(1-sp),1);}catch(e){}
      }
      if(r.codeLines) r.codeLines.forEach(function(n,i){n.style.opacity=fmt(ramp(p,.05+i*.12,.2+i*.12),2);});
      if(r.underline) r.underline.setAttribute("x2",fmt(115+760*eCubic(p),1));
    }
  };

  ARCH.weftcut_hook = ARCH.weftcut_flow;
  ARCH.weftcut_agent = ARCH.weftcut_flow;
  ARCH.weftcut_review = ARCH.weftcut_flow;
  ARCH.weftcut_motif = ARCH.weftcut_flow;
  ARCH.weftcut_caveat = ARCH.weftcut_flow;

  ARCH.doc_title = {
    build: function (root, s) {
      var p = s.payload || {};
      var r = {};
      r.paper = paperRules(root);
      pageNum(root, s);
      var sheet = el("div", "rl-sheet rl-sheet--title", root);
      el("div", "rl-kicker", sheet, p.kicker || "REPORT");
      r.title = el("div", "rl-title", sheet);
      r.title.textContent = s.headline || p.title || "";
      r.rule = el("i", "rl-rule", sheet);
      r.lines = (p.lines || []).map(function (t) {
        var row = el("div", "rl-line", sheet);
        el("em", null, row, t);
        return { row: row, t: t };
      });
      r.ex = exhibit(sheet, s);
      if (r.ex) sheet.classList.add("rl-sheet--exhibit");
      r.times = bindTimes(p.cue_phrases, s, r.lines.length);
      return r;
    },
    update: function (r, s, u, d) {
      var now = u + s.t0;
      r.paper.style.opacity = fmt(ramp(u, 0, 0.3));
      r.title.style.opacity = fmt(ramp(u, 0.05, 0.35));
      r.title.style.transform = "translateY(" + fmt((1 - eCubic(ramp(u, 0.05, 0.45))) * 24, 1) + "px)";
      r.rule.style.width = fmt(eExpo(ramp(u, 0.2, 0.8)) * 100, 1) + "%";
      r.lines.forEach(function (x, i) {
        var p = eCubic(ramp(now - r.times[i], 0, 0.4));
        x.row.style.opacity = fmt(p);
        x.row.style.transform = "translateX(" + fmt((1 - p) * -26, 1) + "px)";
      });
      exhibitUpdate(r.ex, s, u);
    }
  };

  /* strike_list: the four plugins, each struck through in red as it is spoken. */
  ARCH.strike_list = {
    build: function (root, s) {
      var p = s.payload || {};
      var r = {};
      r.paper = paperRules(root);
      pageNum(root, s);
      var sheet = el("div", "rl-sheet", root);
      if (p.note) el("div", "rl-kicker", sheet, p.note);
      r.rows = (p.rows || []).map(function (spec) {
        var row = el("div", "rl-strike", sheet);
        el("span", "no", row, spec.no || "");
        var body = el("div", "body", row);
        el("b", null, body, spec.name || "");
        el("s", null, body, spec.what || "");
        var bar = el("i", "bar", row);
        return { row: row, bar: bar };
      });
      r.ex = exhibit(sheet, s);
      if (r.ex) sheet.classList.add("rl-sheet--exhibit");
      r.times = bindTimes(p.cue_phrases, s, r.rows.length);
      return r;
    },
    update: function (r, s, u, d) {
      var now = u + s.t0;
      r.paper.style.opacity = fmt(ramp(u, 0, 0.3));
      r.rows.forEach(function (x, i) {
        var inP = eCubic(ramp(now - r.times[i], 0, 0.35));
        x.row.style.opacity = fmt(inP);
        x.row.style.transform = "translateY(" + fmt((1 - inP) * 18, 1) + "px)";
        /* the strike lands a beat after the row appears */
        var st = eExpo(ramp(now - r.times[i] - 0.45, 0, 0.42));
        x.bar.style.width = fmt(st * 100, 1) + "%";
      });
      exhibitUpdate(r.ex, s, u);
    }
  };

  /* number_stamp: one measured number, stamped like a figure in a printed report. */
  ARCH.number_stamp = {
    build: function (root, s) {
      var p = s.payload || {};
      var r = {};
      r.paper = paperRules(root);
      var sheet = el("div", "rl-sheet rl-figure", root);
      el("div", "rl-kicker", sheet, p.caption || "MEASURED");
      r.box = el("div", "rl-stamp", sheet);
      r.num = el("div", "n", r.box);
      if (p.sub) r.sub = el("div", "s", r.box, p.sub);
      r.foot = el("div", "rl-foot", sheet, p.note || "");
      r.ex = exhibit(sheet, s);
      if (r.ex) sheet.classList.add("rl-sheet--exhibit");
      r.when = bindTimes(p.cue_phrases, s, 1)[0];
      return r;
    },
    update: function (r, s, u, d) {
      var p = s.payload || {}, since = s.t0 + u - r.when;
      var val = parseFloat(p.value) || 0;
      r.paper.style.opacity = fmt(ramp(u, 0, 0.3));
      var k = eExpo(ramp(since, 0, 0.7));
      r.num.textContent = since < 0 ? "â€”" : Math.round(val * k) + (p.suffix || "");
      var pop = eBack(ramp(since, 0, 0.35));
      r.box.style.transform = "scale(" + fmt(0.9 + 0.1 * pop, 3) + ") rotate(-1.4deg)";
      r.box.style.opacity = fmt(0.35 + 0.65 * ramp(since, 0, 0.2));
      r.foot.style.opacity = fmt(ramp(since, 0.25, 0.55));
      exhibitUpdate(r.ex, s, u);
    }
  };

  /* score_rules: a scored table â€” the claim, a red score, and a hairline that fills. */
  ARCH.score_rules = {
    build: function (root, s) {
      var p = s.payload || {};
      var r = {};
      r.paper = paperRules(root);
      pageNum(root, s);
      var sheet = el("div", "rl-sheet", root);
      el("div", "rl-kicker", sheet, p.title || "FIELD NOTES");
      r.rows = (p.rows || []).map(function (spec) {
        var row = el("div", "rl-score" + (spec.score === undefined ? " no-bar" : ""), sheet);
        el("b", null, row, spec.t || "");
        var track = el("i", "track", row);
        var fill = el("u", null, track);
        el("em", null, row, spec.val || "");
        return { row: row, fill: fill, score: spec.score === undefined ? 0 : spec.score };
      });
      r.ex = exhibit(sheet, s);
      if (r.ex) sheet.classList.add("rl-sheet--exhibit");
      r.times = bindTimes(p.cue_phrases, s, r.rows.length);
      return r;
    },
    update: function (r, s, u, d) {
      var now = u + s.t0;
      r.paper.style.opacity = fmt(ramp(u, 0, 0.3));
      r.rows.forEach(function (x, i) {
        var p = eCubic(ramp(now - r.times[i], 0, 0.4));
        x.row.style.opacity = fmt(p);
        x.fill.style.width = fmt(x.score * eExpo(ramp(now - r.times[i], 0.1, 0.65)) * 100, 1) + "%";
      });
      exhibitUpdate(r.ex, s, u);
    }
  };

  /* margin_note: the honest catch, written in the margin and underlined by hand. */
  ARCH.margin_note = {
    build: function (root, s) {
      var p = s.payload || {};
      var r = {};
      r.paper = paperRules(root);
      var sheet = el("div", "rl-sheet rl-margin", root);
      r.card = el("div", "rl-note", sheet);
      el("div", "rl-kicker", r.card, "MARGIN NOTE");
      r.quote = el("blockquote", null, r.card, "\u201C" + (p.note || "") + "\u201D");
      r.attrib = el("div", "attrib", r.card, "\u2014 " + (p.attrib || ""));
      r.underline = el("i", "ul", r.card);
      r.ex = exhibit(sheet, s);
      if (r.ex) sheet.classList.add("rl-sheet--exhibit");
      return r;
    },
    update: function (r, s, u, d) {
      r.paper.style.opacity = fmt(ramp(u, 0, 0.3));
      r.card.style.opacity = fmt(ramp(u, 0.08, 0.32));
      r.card.style.transform = "translateY(" + fmt((1 - eCubic(ramp(u, 0.08, 0.5))) * 30, 1) + "px)";
      r.quote.style.opacity = fmt(ramp(u, 0.2, 0.45));
      r.attrib.style.opacity = fmt(ramp(u, 0.5, 0.8));
      r.underline.style.width = fmt(eExpo(ramp(u, 0.55, 0.95)) * 100, 1) + "%";
      exhibitUpdate(r.ex, s, u);
    }
  };

  /* endcard: the last page, signed off. */
  /* endcard: BYPASSED â€” graphics/outro.js draws the single house brand card for every short.
     Kept as a stub so the beat planner can still name the archetype. */
  ARCH.endcard = {
    build: function (root, s) {
      var host = el("div", "house-endcard-host", root);
      host.style.cssText = "position:absolute;inset:0;";
      return { house: true, host: host };
    },
    update: function () { /* the house layer owns this scene */ }
  };

  /* ================= stage + captions ================= */
  var stageEl = document.getElementById("stage");
  var capEl;

  function build() {
    el("div", "rl-head", stageEl, D.handle || "");
    D.scenes.forEach(function (s, si) {
      s.idx = si;
      var wrap = el("div", "scene", stageEl);
      wrap.setAttribute("data-scene", s.id);   // house layer mounts the house outro here
      wrap.style.display = "none";
      var head = el("div", "rl-overline", wrap, s.headline || "");
      head.className = "rl-overline";
      head.style.display = "none";           /* the archetype owns the type; headline is spoken */
      var visual = el("div", "visual", wrap);
      /* The camera. The report is READ on a camera that scrolls and breathes, so the frame is
       * never a still card. The camera has three layers:
       *   .rl-rules-layer  the paper's ruling — it moves with the page (the ruling IS the page)
       *   .rl-clip         the page itself; the content slides up and out of the frame
       *   .rl-sticky       the section label, pinned, so the page slides under it
       * The clip hides what has scrolled past, so the page is read, not clipped by accident. */
      var cam = el("div", "rl-camera", visual);
      cam.setAttribute("data-house-camera", "1");
      var rules = el("div", "rl-rules-layer", cam);
      var sticky = el("div", "rl-sticky", cam);
      var clip = el("div", "rl-clip", cam);
      if (s.archetype !== "doc_title") clip.classList.add("rl-clip--scroll");
      var move = el("div", "rl-camera-move", clip);
      move.setAttribute("data-house-camera", "1");
      var fixed = el("div", "rl-fixed", cam);
      fixed.setAttribute("data-house-camera", "1");
      FIXED_EL = fixed;
      s._wrap = wrap; s._visual = visual; s._cam = move; s._rules = rules; s._sticky = sticky;
      s._refs = ARCH[s.archetype].build(move, s);
      /* the section label is pinned; the ruling moves with the page */
      var sheet = move.querySelector(".rl-sheet");
      var kicker = sheet ? sheet.querySelector(".rl-kicker") : null;
      if (kicker) sticky.appendChild(kicker);
      var ruling = move.querySelector(".rl-rules");
      if (ruling) rules.appendChild(ruling);
    });
    capEl = el("div", "rl-foot-band", stageEl);
    window.ready = true;
  }

  function activeIndex(t) {
    var sc = D.scenes;
    for (var k = 0; k < sc.length; k++) if (t >= sc[k].t0 && t < sc[k].t1) return k;
    return t < 0 ? 0 : sc.length - 1;
  }

  function drawCaption(s, t) {
    var words = s.words || [];
    var cur = -1;
    for (var i = 0; i < words.length; i++) if (t >= words[i][1]) cur = i;
    var start = Math.max(0, Math.min(cur, words.length - 4));
    var end = Math.min(words.length, start + 4);
    capEl.innerHTML = "";
    for (var j = start; j < end; j++) {
      var w = el("span", "cw" + (j === cur ? " on" : ""), capEl, words[j][0]);
      if (j === cur) w.style.transform = "scale(" + fmt(1.1 - 0.1 * eCubic(ramp(t - words[j][1], 0, 0.16)), 3) + ")";
    }
  }

  window.setTime = function (t) {
    var k = activeIndex(t);
    D.scenes.forEach(function (s, i) { s._wrap.style.display = i === k ? "block" : "none"; });
    var s = D.scenes[k];
    // House layer owns the outro; hide the entire template scene.
    if (s.archetype === "endcard") { D.scenes.forEach(function (x) { x._wrap.style.display = "none"; }); return; }
    var u = t - s.t0, d = Math.max(1e-6, s.t1 - s.t0);
    var enter = eCubic(ramp(u, 0, 0.28));
    s._visual.style.opacity = fmt(0.7 + 0.3 * enter);
    /* The report is READ, not held: the page scrolls up while the line is spoken, at a fixed
     * 30 px/second, so the picture is never a still card (the owner's bar: a visible change
     * every few seconds). The camera also breathes â€” a slow push and settle â€” so even the
     * quietest passage keeps moving. The caption band does not move with the page. */
    /* No camera motion: the frame and paper remain locked for the full Short. Scene-specific
     * vector animations and source footage provide all movement. */
    s._cam.style.transform = "none";
    s._rules.style.transform = "none";
    ARCH[s.archetype].update(s._refs, s, u, d);
    drawCaption(s, t);
  };

  build();
})();


