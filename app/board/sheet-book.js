// Workbook format and sheet commands. This factory also travels with standalone HTML copies.
globalThis.flowSheets = function flowSheets(config = {}) {
  const width = 238, height = 128, noteHeight = 190;
  const papers = ['Yellow', 'Mint', 'Blue', 'Rose', 'Lilac'];
  const isSticky = n => n?.shape === 'sticky';
  const isGroup = n => n?.shape === 'group';
  const isImage = n => n?.shape === 'image';
  const isFlowShape = n => n && !isSticky(n) && !isGroup(n) && !isImage(n);
  const minNoteWidth = 184, minNoteHeight = 114;
  const minGroupWidth = 160, minGroupHeight = 100;
  const groupWidth = 440, groupHeight = 260;
  const defaultStage = 'Existing';
  const itemWidth = n => isImage(n) ? n.width : isGroup(n) ? n.width ?? groupWidth : isSticky(n) ? n.width ?? width : width;
  const itemHeight = n => isImage(n) ? n.height : isGroup(n) ? n.height ?? groupHeight : isSticky(n) ? n.height ?? noteHeight : height;
  const minWidth = n => isGroup(n) ? minGroupWidth : minNoteWidth;
  const minHeight = n => isGroup(n) ? minGroupHeight : minNoteHeight;
  const sticky = (id, x, y, note = '', paper = 'Yellow') =>
    ({id, x, y, shape:'sticky', title:'Sticky note', note, paper, width, height:noteHeight});
  const shapes = {
    process: ['Process', 'M2 2 H236 V126 H2 Z'],
    decision: ['Decision', 'M119 2 L236 64 L119 126 L2 64 Z'],
    terminal: ['Start / End', 'M64 2 H174 A62 62 0 0 1 174 126 H64 A62 62 0 0 1 64 2 Z'],
    io: ['Input / Output', 'M30 2 H236 L208 126 H2 Z'],
    store: ['Data store', 'M2 16 C2 -3 236 -3 236 16 V112 C236 131 2 131 2 112 Z M2 16 C2 35 236 35 236 16'],
    document: ['Document', 'M2 2 H236 V113 C178 79 62 147 2 113 Z']
  };
  const hasShape = type => Object.prototype.hasOwnProperty.call(shapes, type);
  const sides = {left: [-1, 0], right: [1, 0], top: [0, -1], bottom: [0, 1]};
  const defaultShapes = new Map((config.nodes || []).map(n => [n.id, n.shape]));
  const isPoint = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite);
  const minFont = 9, maxFont = 32;
  const validFont = size => Number.isInteger(size) && size>=minFont && size<=maxFont;

  // Only the graph data crosses the import boundary. HTML, styles and scripts
  // in somebody else's saved copy never enter the live document.
  function readGraph(value) {
    if (!value || !Array.isArray(value.nodes) || !Array.isArray(value.links)) {
      throw new Error('Missing shapes or arrows.');
    }
    const ids = new Set(), ports = new Set();
    const nodes = value.nodes.map(n => {
      if (!n || typeof n.id !== 'string' || !n.id || ids.has(n.id) ||
          !Number.isFinite(n.x) || !Number.isFinite(n.y) ||
          typeof n.title !== 'string' || !n.title.trim() ||
          (n.fontSize != null && !validFont(n.fontSize)) ||
          (n.sheetId != null && typeof n.sheetId !== 'string') ||
          (n.note != null && typeof n.note !== 'string') ||
          (n.cat != null && typeof n.cat !== 'string') ||
          (n.shape != null && isFlowShape(n) && !hasShape(n.shape))) {
        throw new Error('A shape has invalid fields or a duplicate ID.');
      }
      ids.add(n.id);
      const fontSize = n.fontSize ?? undefined;
      if (isImage(n)) {
        if (![n.width,n.height].every(v=>Number.isSafeInteger(v) && v>0 && v<=32768) ||
            typeof n.src !== 'string' || !/^data:image\/(?:png|jpeg|webp|gif);base64,[A-Za-z0-9+/]+=*$/.test(n.src))
          throw new Error('Expected an embedded PNG, JPEG, WebP or GIF image.');
        return {id:n.id, shape:'image', x:n.x, y:n.y, width:n.width, height:n.height, title:n.title, src:n.src};
      }
      if (isGroup(n)) {
        const w=itemWidth(n), h=itemHeight(n);
        if (!Number.isSafeInteger(w) || !Number.isSafeInteger(h) || w<minGroupWidth || h<minGroupHeight)
          throw new Error('Invalid group dimensions.');
        return {id:n.id, x:n.x, y:n.y, shape:'group', title:n.title, width:w, height:h, fontSize,
                paper:papers.includes(n.paper) ? n.paper : undefined};
      }
      if (isSticky(n)) {
        const w=itemWidth(n), h=itemHeight(n);
        if (!Number.isSafeInteger(w) || !Number.isSafeInteger(h) || w<minNoteWidth || h<minNoteHeight)
          throw new Error('Invalid sticky note dimensions.');
        return {...sticky(n.id,n.x,n.y,n.note ?? '',papers.includes(n.paper) ? n.paper : 'Yellow'),
                fontSize, width:w, height:h,
                chapter:Number.isSafeInteger(n.chapter) && n.chapter>=0 ? n.chapter : undefined};
      }
      ports.add(n.id);
      const shape = n.shape || defaultShapes.get(n.id) || 'process';
      return {id: n.id, x: n.x, y: n.y, title: n.title, cat: n.cat || defaultStage, sheetId: n.sheetId || undefined,
              note: n.note || '', shape: hasShape(shape) ? shape : 'process', fontSize, compact:n.compact === true};
    });
    const links = value.links.map(pair => {
      if (!Array.isArray(pair) || pair.length < 2 || pair.length > 4 ||
          !ports.has(pair[0]) || !ports.has(pair[1]) ||
          (pair.length >= 3 && typeof pair[2] !== 'string')) {
        throw new Error('An arrow is invalid or points to a missing shape.');
      }
      if (pair.length === 4) {
        const pins = pair[3];
        if (!pins || typeof pins !== 'object' || Array.isArray(pins) ||
            Object.entries(pins).some(([k,v]) => {
              if (k === 'points') return !Array.isArray(v) || !v.every(isPoint);
              if (k === 'offset') return !isPoint(v);
              if (k === 'fontSize') return !validFont(v);
              if (k === 'labelWidth') return !Number.isFinite(v) || v<=0;
              return !['from','to'].includes(k) || !Object.hasOwn(sides, v);
            })) throw new Error('Invalid arrow attachment.');
        return [pair[0], pair[1], pair[2], {...pins}];
      }
      return pair.slice();
    });
    return {nodes, links};
  }

  const blank = () => ({nodes: [], links: []});
  const copy = value => JSON.parse(JSON.stringify(value));
  const newSheet = (id, name, graph) => ({id, name, graph, hidden: false, protected: false, color: ''});
  const current = book => book.sheets.find(s => s.id === book.activeId);
  const uid = () => 'sheet-' + Date.now().toString(36) + Math.random().toString(36).slice(2);
  const unmark = name => name.replace(/^\*\*\s*/, '').trim() || name;

  function createLinked(book, title) {
    const base = unmark(title).slice(0, 56);
    let name = base, i = 2;
    while (book.sheets.some(s => s.name.toLowerCase() === name.toLowerCase())) name = base + ' (' + i++ + ')';
    const sheet = newSheet(uid(), name, blank());
    book.sheets.push(sheet);
    return sheet.id;
  }

  // Older diagrams marked subprocesses with **. Infer a link only for a unique
  // match. A renamed sheet stays linked by ID, independently of the caption.
  function resolveLinks(sheets) {
    for (const sheet of sheets) for (const n of sheet.graph.nodes) {
      if (n.shape === 'group') continue;
      if (n.sheetId) {
        if (!sheets.some(s => s !== sheet && s.id === n.sheetId)) delete n.sheetId;
      } else if (n.title.startsWith('**')) {
        const title = unmark(n.title);
        const matches = sheets.filter(s => unmark(s.name).toLowerCase() === title.toLowerCase());
        if (matches.length !== 1 || matches[0] === sheet) continue;
        n.sheetId = matches[0].id;
        n.title = title;
        matches[0].name = unmark(matches[0].name);
      }
    }
  }

  function read(value) {
    if (!value || !Object.hasOwn(value, 'sheets')) {
      const sheet = newSheet('sheet-1', 'Sheet1', readGraph(value));
      resolveLinks([sheet]);
      return {version: 2, activeId: sheet.id, sheets: [sheet]};
    }
    if (!Array.isArray(value.sheets) || !value.sheets.length || value.version !== 2)
      throw new Error('Unrecognized workbook format.');
    const ids = new Set();
    const sheets = value.sheets.map(s => {
      if (!s || typeof s.id !== 'string' || !s.id || ids.has(s.id) ||
          typeof s.name !== 'string' || !s.name.trim() || s.name.length > 64 ||
          (s.color && !/^#[0-9a-f]{6}$/i.test(s.color))) throw new Error('Invalid sheet.');
      ids.add(s.id);
      return {...newSheet(s.id, s.name, readGraph(s.graph)), color: s.color || '',
              hidden: s.hidden === true, protected: s.protected === true};
    });
    if (!sheets.some(s => s.id === value.activeId && !s.hidden)) throw new Error('Missing active sheet.');
    resolveLinks(sheets);
    return {version: 2, activeId: value.activeId, sheets};
  }

  // A browser backup can have the same IDs as the shared starter workbook.
  // Keep links within the imported set and leave the live sheets alone.
  function append(book, imported) {
    const ids = new Map(imported.sheets.map(s => [s.id, uid()]));
    const names = new Set(book.sheets.map(s => s.name.toLowerCase()));
    for (const sheet of imported.sheets) {
      const base = sheet.name.slice(0,56);
      let i = 2;
      while (names.has(sheet.name.toLowerCase())) sheet.name = base + ' (' + i++ + ')';
      names.add(sheet.name.toLowerCase());
      sheet.id = ids.get(sheet.id);
      for (const n of sheet.graph.nodes) if (n.sheetId) n.sheetId = ids.get(n.sheetId);
      book.sheets.push(sheet);
    }
    book.activeId = ids.get(imported.activeId);
  }

  // Apply one command. False means the workbook was left untouched.
  function change(book, action, id, value) {
    const sheets = book.sheets, index = sheets.findIndex(s => s.id === id), s = sheets[index];
    const used = name => sheets.some(other => other.name.toLowerCase() === name.toLowerCase());
    if (action === 'add') {
      let n = 1; while (used('Sheet' + n)) n++;
      const sheet = newSheet(uid(), 'Sheet' + n, blank());
      sheets.push(sheet); book.activeId = sheet.id; return true;
    }
    if (!s) return false;
    if (action === 'select' || action === 'show') {
      if ((s.hidden && action === 'select') || (!s.hidden && book.activeId === id)) return false;
      s.hidden = false; book.activeId = id;
    } else if (action === 'duplicate') {
      const base = ('Copy of ' + s.name).slice(0, 56);
      let name = base, n = 2; while (used(name)) name = base + ' (' + n++ + ')';
      const sheet = {...copy(s), id: uid(), name, hidden: false, protected: false};
      sheets.splice(index + 1, 0, sheet); book.activeId = sheet.id;
    } else if (action === 'rename') {
      const name = String(value ?? '').trim();
      if (!name || name.length>64 || sheets.some(other => other !== s && other.name.toLowerCase() === name.toLowerCase())) return false;
      s.name = name;
    } else if (action === 'color') {
      if (value !== '' && !/^#[0-9a-f]{6}$/i.test(value)) return false;
      s.color = value;
    } else if (action === 'hide' || action === 'delete') {
      if (action === 'delete' && s.protected) return false;
      const others = sheets.filter(other => other !== s && !other.hidden);
      if (!others.length) return false;
      if (book.activeId === id) book.activeId = (sheets.slice(index+1).find(other => !other.hidden) || others.at(-1)).id;
      if (action === 'hide') s.hidden = true;
      else {
        sheets.splice(index, 1);
        for (const other of sheets) for (const n of other.graph.nodes) if (n.sheetId === id) delete n.sheetId;
      }
    } else if (action === 'reorder') {
      const visible = sheets.filter(other => !other.hidden), from = visible.indexOf(s);
      if (from < 0 || !Number.isInteger(value) || value < 0 || value >= visible.length || value === from) return false;
      visible.splice(from, 1);
      visible.splice(value, 0, s);
      let i = 0;
      book.sheets = sheets.map(other => other.hidden ? other : visible[i++]);
    } else if (action === 'left' || action === 'right') {
      const step = action === 'left' ? -1 : 1;
      let target = index + step; while (sheets[target]?.hidden) target += step;
      if (!sheets[target]) return false;
      [sheets[index], sheets[target]] = [sheets[target], s];
    } else if (action === 'protect') s.protected = !s.protected;
    else return false;
    return true;
  }
  return {read, append, current, change, createLinked, unmark, resolveLinks,
    width, height, noteHeight, papers, isSticky, isGroup, isImage, isFlowShape,
    groupWidth, groupHeight, defaultStage, itemWidth, itemHeight, minWidth, minHeight,
    sticky, shapes, hasShape, sides, minFont, maxFont, readGraph};
};
