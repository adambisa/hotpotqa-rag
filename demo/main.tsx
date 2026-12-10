import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { createTimeline, svg, stagger } from 'animejs'
import data from './traces.json'

// ---- traces.json shape (written by export_traces.py) ----
type Page = { id: number | string; title: string; snippet: string; score: number; is_gold: boolean }
type Trace = {
  id: string
  question: string
  type: 'bridge' | 'comparison'
  gold_answer: string
  answer: string
  em: number
  f1: number
  bridge: string | null
  hop1: Page[]
  hop2: Page[]
  final: Page[]
}
const traces = data as Trace[]

// ---- fixed layout: 6 columns, no layout library ----
const W = 1320, H = 520, NW = 190, NH = 62
const COLS = [105, 325, 545, 765, 985, 1205] // x centres: question, hop1, bridge, hop2, final, answer
const ys = (n: number) => Array.from({ length: n }, (_, i) => H / 2 + (i - (n - 1) / 2) * 96)

type Node = { key: string; stage: number; x: number; y: number; kind: string; label: string; sub?: string; page?: Page }
type Edge = { key: string; stage: number; from: Node; to: Node }

function layout(t: Trace) {
  const q: Node = { key: 'q', stage: 0, x: COLS[0], y: H / 2, kind: 'question', label: 'Question', sub: t.type }
  const pageNode = (p: Page, stage: number, i: number, n: number, col: number, pre: string, via = ''): Node => ({
    key: `${pre}-${p.id}`, stage, x: COLS[col], y: ys(n)[i], kind: p.is_gold ? 'page gold' : 'page',
    label: p.title, sub: `${via}score ${p.score.toFixed(2)}`, page: p,
  })
  const via = (p: Page) => t.hop2.some(h => h.id === p.id) ? 'hop 2 · ' : t.hop1.some(h => h.id === p.id) ? 'hop 1 · ' : ''
  const hop1 = t.hop1.slice(0, 5).map((p, i, a) => pageNode(p, 1, i, a.length, 1, 'h1'))
  const br: Node = { key: 'b', stage: 2, x: COLS[2], y: H / 2, kind: 'bridge', label: t.bridge ?? 'no bridge', sub: 'bridge entity' }
  const hop2 = t.hop2.slice(0, 5).map((p, i, a) => pageNode(p, 3, i, a.length, 3, 'h2'))
  const fin = t.final.slice(0, 5).map((p, i, a) => pageNode(p, 4, i, a.length, 4, 'f', via(p)))
  const ans: Node = {
    key: 'a', stage: 5, x: COLS[5], y: H / 2, kind: t.em ? 'answer ok' : 'answer',
    label: t.answer, sub: `EM ${t.em} · F1 ${t.f1.toFixed(2)}`,
  }
  const nodes = [q, ...hop1, br, ...hop2, ...fin, ans]
  const edges: Edge[] = []
  const link = (from: Node, to: Node) => edges.push({ key: `${from.key}>${to.key}`, stage: to.stage, from, to })
  hop1.forEach(n => { link(q, n); link(n, br) })
  hop2.forEach(n => link(br, n))
  // hop-2 pages flow into the merged list; hop-1 pages say "hop 1" instead (edges skipping a column cross nodes)
  fin.forEach(f => hop2.filter(n => n.page!.id === f.page!.id).forEach(n => link(n, f)))
  fin.forEach(f => link(f, ans))
  // edges into the bridge belong to the bridge stage
  edges.forEach(e => { if (e.to === br) e.stage = 2 })
  return { nodes, edges }
}

const path = ({ from, to }: Edge) => {
  const x1 = from.x + NW / 2, x2 = to.x - NW / 2, mx = (x1 + x2) / 2
  return `M${x1},${from.y} C${mx},${from.y} ${mx},${to.y} ${x2},${to.y}`
}

function App() {
  const [idx, setIdx] = useState(0)
  const [run, setRun] = useState(0)
  const [sel, setSel] = useState<Page | null>(null)
  const stage = useRef<HTMLDivElement>(null)
  const t = traces[idx]
  const { nodes, edges } = layout(t)

  useEffect(() => {
    const root = stage.current!
    root.classList.remove('done')
    const tl = createTimeline({ defaults: { ease: 'outQuad' }, onComplete: () => root.classList.add('done') })
    for (let s = 0; s <= 5; s++) {
      const es = root.querySelectorAll(`path[data-stage="${s}"]`)
      const ns = root.querySelectorAll(`.node[data-stage="${s}"]`)
      if (es.length) tl.add(svg.createDrawable(es), { draw: ['0 0', '0 1'], duration: 350, delay: stagger(50) }, s ? '+=100' : 0)
      if (ns.length) tl.add(ns, { opacity: [0, 1], scale: [0.85, 1], duration: 300, delay: stagger(70) }, es.length ? '-=150' : '+=0')
    }
    return () => { tl.revert() }
  }, [idx, run])

  const pick = (i: number) => { setSel(null); setIdx((i + traces.length) % traces.length) }

  return (
    <main>
      <style>{css}</style>
      <header>
        <h1>Multi-hop retrieval replay</h1>
        <div className="controls">
          <button onClick={() => pick(idx - 1)}>‹</button>
          <select value={idx} onChange={e => pick(+e.target.value)}>
            {traces.map((tr, i) => <option key={tr.id} value={i}>{i + 1}. {tr.question}</option>)}
          </select>
          <button onClick={() => pick(idx + 1)}>›</button>
          <button className="primary" onClick={() => { setSel(null); setRun(r => r + 1) }}>Replay</button>
        </div>
      </header>

      <section className="q">
        <p className="question">{t.question}</p>
        <p className="meta">
          <span className="tag">{t.type}</span> gold answer: <b>{t.gold_answer}</b>
        </p>
      </section>

      <div className="stage" ref={stage} key={`${idx}-${run}`} style={{ width: W, height: H }}>
        <div className="cols">
          {['question', 'hop 1', 'bridge', 'hop 2', 'merged top 5', 'answer'].map((c, i) => (
            <span key={c} style={{ left: COLS[i] - NW / 2, width: NW }}>{c}</span>
          ))}
        </div>
        <svg width={W} height={H}>
          {edges.map(e => <path key={e.key} d={path(e)} data-stage={e.stage} className={e.to.page?.is_gold && e.from.page?.is_gold ? 'gold' : ''} />)}
        </svg>
        {nodes.map(n => (
          <div
            key={n.key}
            className={`node ${n.kind}`}
            data-stage={n.stage}
            style={{ left: n.x - NW / 2, top: n.y - NH / 2, width: NW, height: NH, opacity: 0 }}
            onClick={() => n.page && setSel(n.page)}
            title={n.page?.snippet ?? (n.kind === 'question' ? t.question : n.label)}
          >
            <div className="label">{n.label}</div>
            {n.sub && <div className="sub">{n.sub}</div>}
          </div>
        ))}
      </div>

      <section className="detail">
        {sel ? (
          <>
            <b>{sel.title}</b> {sel.is_gold && <span className="tag gold">gold</span>} <span className="sub">score {sel.score.toFixed(2)}</span>
            <p>{sel.snippet}</p>
          </>
        ) : (
          <p className="sub">Click a page to read its snippet. Gold supporting pages glow.</p>
        )}
      </section>
    </main>
  )
}

const css = `
* { box-sizing: border-box; }
body { margin: 0; font: 14px/1.4 system-ui, -apple-system, sans-serif; background: #0f1115; color: #e6e6e6; }
main { max-width: ${W + 40}px; margin: 0 auto; padding: 24px 20px; }
header { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
h1 { font-size: 18px; font-weight: 600; margin: 0; }
.controls { display: flex; gap: 6px; }
select, button { background: #1a1d24; color: inherit; border: 1px solid #2c313c; border-radius: 6px; padding: 6px 10px; font: inherit; }
select { max-width: 520px; }
button { cursor: pointer; }
button:hover, select:hover { border-color: #4a5160; }
button.primary { background: #3b5bdb; border-color: #3b5bdb; }
.q { margin: 18px 0 8px; }
.question { font-size: 20px; margin: 0 0 6px; }
.meta { color: #9aa0aa; margin: 0; }
.tag { display: inline-block; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; padding: 1px 6px; border-radius: 4px; background: #2c313c; color: #c7ccd6; margin-right: 6px; }
.tag.gold { background: #5c4813; color: #ffd66b; }
.stage { position: relative; margin-top: 8px; }
.cols span { position: absolute; top: 0; text-align: center; font-size: 11px; text-transform: uppercase; letter-spacing: .06em; color: #6b7280; }
svg { position: absolute; inset: 0; }
path { fill: none; stroke: #3a404c; stroke-width: 1.5; }
path.gold { stroke: #b38a1e; stroke-width: 2; }
.node { position: absolute; padding: 8px 10px; border-radius: 8px; background: #1a1d24; border: 1px solid #2c313c; overflow: hidden; cursor: default; }
.node.page { cursor: pointer; }
.node.page:hover { border-color: #4a5160; }
.label { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sub { font-size: 12px; color: #9aa0aa; }
.node.question { background: #1e2433; border-color: #3b5bdb; }
.node.bridge { background: #2a1f3d; border-color: #7c5cff; }

.node.answer .label { font-size: 16px; white-space: normal; }
.node.answer { background: #3a1f24; border-color: #c2414b; }
.node.answer.ok { background: #16301f; border-color: #2f9e44; }
.node.gold { border-color: #f2b705; }
.done .node.gold { animation: glow 1.6s ease-in-out infinite alternate; }
@keyframes glow { from { box-shadow: 0 0 4px rgba(242,183,5,.25); } to { box-shadow: 0 0 18px rgba(242,183,5,.7); } }
.detail { margin-top: 12px; min-height: 64px; padding: 12px 14px; border: 1px solid #2c313c; border-radius: 8px; background: #14171d; }
.detail p { margin: 6px 0 0; }
`

createRoot(document.getElementById('root')!).render(<App />)
