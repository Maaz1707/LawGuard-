import Link from "next/link";
import {
  ArrowRight, BookOpen, CheckCircle2, CircleHelp, FileCheck2, LockKeyhole,
  MessageSquareText, Scale, SearchCheck, ShieldCheck, Sparkles,
} from "lucide-react";

const journey = [
  [MessageSquareText, "Describe what happened", "Write the situation in your own words and add the event date if you know it."],
  [SearchCheck, "Get a careful assessment", "LawGuard checks potentially relevant IPC provisions and finds source-linked BNS correspondence."],
  [CircleHelp, "Fill important gaps", "Neutral follow-up questions identify missing dates, places or actions without suggesting an answer."],
  [FileCheck2, "Save and review", "Keep the assessment with your case, download a clear summary and request expert review."],
] as const;

export default function Landing() {
  return <main className="min-h-screen bg-white text-slate-950">
    <nav className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 md:px-8">
        <Link href="/" className="flex items-center gap-2.5 font-bold tracking-tight"><span className="grid size-9 place-items-center rounded-lg bg-[#0b2542] text-white"><ShieldCheck size={20}/></span>LawGuard</Link>
        <div className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex"><Link href="#how" className="hover:text-slate-950">How it works</Link><Link href="#safeguards" className="hover:text-slate-950">Safeguards</Link><Link href="#about" className="hover:text-slate-950">About the project</Link></div>
        <Link href="/workspace" className="inline-flex items-center gap-2 rounded-lg bg-[#0b2542] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#12375f]">Start now <ArrowRight size={16}/></Link>
      </div>
    </nav>

    <section className="relative overflow-hidden border-b border-slate-200 bg-[#f7f9fc]">
      <div className="soft-grid absolute inset-0 opacity-60" />
      <div className="relative mx-auto grid max-w-7xl gap-14 px-5 py-20 md:px-8 md:py-28 lg:grid-cols-[1.12fr_.88fr] lg:items-center">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-bold text-blue-800"><Sparkles size={14}/> Evidence-grounded legal decision support</div>
          <h1 className="mt-7 max-w-3xl text-5xl font-semibold leading-[1.02] tracking-[-.045em] text-[#071a2e] md:text-7xl">Understand which laws may be relevant—and what is still unclear.</h1>
          <p className="mt-7 max-w-2xl text-lg leading-8 text-slate-600">Describe a situation in everyday language. LawGuard identifies potentially relevant criminal-law provisions, shows official sources, asks for missing details and keeps expert review in the loop.</p>
          <div className="mt-9 flex flex-col gap-3 sm:flex-row"><Link href="/workspace" className="inline-flex min-h-12 items-center justify-center gap-2 rounded-lg bg-blue-700 px-6 font-semibold text-white shadow-lg shadow-blue-700/15 hover:bg-blue-800">Start an analysis <ArrowRight size={18}/></Link><Link href="#how" className="inline-flex min-h-12 items-center justify-center rounded-lg border border-slate-300 bg-white px-6 font-semibold text-slate-800 hover:border-slate-400">See how it works</Link></div>
          <p className="mt-5 flex items-center gap-2 text-sm text-slate-500"><LockKeyhole size={15}/> Runs locally by default. Your case is not sent to an external AI service.</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xl shadow-slate-900/10 md:p-7">
          <div className="flex items-center justify-between border-b border-slate-200 pb-5"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-blue-700">Example assessment</p><p className="mt-1 font-semibold">A threat during a dispute</p></div><span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-900">Review needed</span></div>
          <div className="mt-6 space-y-5">
            <div className="flex gap-3"><span className="grid size-9 shrink-0 place-items-center rounded-lg bg-blue-50 text-blue-700"><Scale size={18}/></span><div><p className="text-sm font-semibold">Potentially relevant provision</p><p className="mt-1 text-sm leading-6 text-slate-600">IPC section 506 may be relevant to an alleged criminal threat. This is a model-supported candidate, not a legal conclusion.</p></div></div>
            <div className="flex gap-3"><span className="grid size-9 shrink-0 place-items-center rounded-lg bg-teal-50 text-teal-700"><BookOpen size={18}/></span><div><p className="text-sm font-semibold">Official source attached</p><p className="mt-1 text-sm leading-6 text-slate-600">The assessment links to statutory text and keeps IPC predictions separate from candidate BNS correspondence.</p></div></div>
            <div className="rounded-xl bg-amber-50 p-4"><p className="text-xs font-bold uppercase tracking-wider text-amber-900">Information still needed</p><p className="mt-2 text-sm text-amber-950">Where did the alleged event occur, and when did it happen?</p></div>
          </div>
        </div>
      </div>
    </section>

    <section id="how" className="mx-auto max-w-7xl px-5 py-20 md:px-8 md:py-24"><div className="max-w-2xl"><p className="text-xs font-bold uppercase tracking-[.2em] text-blue-700">A simpler legal research journey</p><h2 className="mt-4 text-4xl font-semibold tracking-tight text-[#071a2e] md:text-5xl">From your account to practical next steps.</h2></div><div className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-4">{journey.map(([Icon,title,body],index)=><article key={title} className="rounded-xl border border-slate-200 p-6"><div className="flex items-center justify-between"><span className="grid size-11 place-items-center rounded-xl bg-slate-100 text-[#0b2542]"><Icon size={21}/></span><span className="font-mono text-xs font-semibold text-slate-600">0{index+1}</span></div><h3 className="mt-6 font-semibold">{title}</h3><p className="mt-2 text-sm leading-6 text-slate-600">{body}</p></article>)}</div></section>

    <section id="safeguards" className="bg-[#071a2e] text-white"><div className="mx-auto grid max-w-7xl gap-12 px-5 py-20 md:px-8 lg:grid-cols-2 lg:items-center"><div><p className="text-xs font-bold uppercase tracking-[.2em] text-cyan-300">Built for responsible use</p><h2 className="mt-4 text-4xl font-semibold tracking-tight">Clear about what the system knows—and what it does not.</h2><p className="mt-6 leading-7 text-slate-300">LawGuard supports research and qualified review. It does not decide guilt, establish facts or replace a lawyer, police officer, court or authorised legal professional.</p></div><div className="space-y-4">{["Potential provisions are clearly labelled as candidates.","No BNS mapping is presented as legally approved without qualified review.","Missing information and uncertainty remain visible.","Every retrieved statutory reference is checked against the local source index."].map(item=><div key={item} className="flex gap-3 rounded-xl border border-slate-700 bg-white/5 p-4"><CheckCircle2 className="mt-0.5 shrink-0 text-cyan-300" size={20}/><p className="text-sm leading-6 text-slate-200">{item}</p></div>)}</div></div></section>

    <section id="about" className="mx-auto max-w-7xl px-5 py-16 md:px-8"><div className="flex flex-col justify-between gap-8 rounded-2xl bg-slate-100 p-7 md:flex-row md:items-center md:p-10"><div><p className="text-xs font-bold uppercase tracking-[.2em] text-blue-700">Bachelor of Engineering project</p><h2 className="mt-3 text-2xl font-semibold">A real machine-learning system—not a chatbot wrapper.</h2><p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">The active baseline was trained on genuine legal data. Research metrics and dataset tools are kept in a separate, authorised Research Lab so the main experience stays focused on case understanding.</p></div><Link href="/workspace" className="inline-flex shrink-0 items-center gap-2 font-semibold text-blue-700">Open LawGuard <ArrowRight size={17}/></Link></div></section>

    <footer className="border-t border-slate-200 px-5 py-8 text-sm text-slate-500"><div className="mx-auto flex max-w-7xl flex-col justify-between gap-3 md:flex-row"><span>© 2026 LawGuard · Research decision-support software</span><span>Not legal advice · Qualified review required</span></div></footer>
  </main>;
}
