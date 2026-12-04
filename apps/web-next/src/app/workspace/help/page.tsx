import Link from "next/link";
import { ArrowRight, BookOpen, CircleHelp, FileCheck2, LockKeyhole, Scale, ShieldAlert } from "lucide-react";
import { Card } from "@/components/ui";
import { PageHeader } from "@/components/app-shell";

const terms = [
  [Scale, "Potential provision", "A law the model suggests for a qualified person to examine. It is not a finding that the law applies."],
  [BookOpen, "Candidate BNS correspondence", "An official-source link between an IPC and BNS section. Correspondence does not prove legal equivalence."],
  [CircleHelp, "Information still needed", "A neutral question about a missing date, place, action or relationship that could change the assessment."],
  [ShieldAlert, "Safe pause", "LawGuard stops when the language, evidence or available legal review is insufficient instead of presenting unsupported certainty."],
] as const;

export default function HelpPage() {
  return <>
    <PageHeader eyebrow="Help" title="How to use LawGuard safely" description="A short guide to creating a useful assessment and understanding what the result can—and cannot—tell you." />
    <div className="grid gap-6 lg:grid-cols-[1.1fr_.9fr]">
      <Card className="p-6 md:p-7"><h2 className="text-xl font-semibold">Create a useful assessment</h2><ol className="mt-6 space-y-5">{[["Describe allegations, not conclusions","Explain what is alleged to have happened in neutral words. Avoid labels such as ‘guilty’ or ‘fraudster’."],["Add known dates and locations","The alleged event date—not only the filing date—can matter around changes in law."],["Answer only what is known","It is acceptable to say that information is unknown. Do not guess to make a provision appear relevant."],["Check the original source","Open the statutory source and ask a qualified professional to review the facts and current law."]].map(([title,body],index)=><li key={title} className="flex gap-4"><span className="grid size-8 shrink-0 place-items-center rounded-full bg-blue-700 text-sm font-bold text-white">{index+1}</span><div><h3 className="font-semibold">{title}</h3><p className="mt-1 text-sm leading-6 text-slate-600">{body}</p></div></li>)}</ol><Link href="/workspace/analyse" className="mt-7 inline-flex min-h-11 items-center gap-2 rounded-lg bg-blue-700 px-4 text-sm font-semibold text-white hover:bg-blue-800">Start an analysis <ArrowRight size={16}/></Link></Card>
      <div className="space-y-6"><Card className="p-6"><div className="flex items-center gap-3"><FileCheck2 className="text-blue-700"/><h2 className="font-semibold">How to read the result</h2></div><div className="mt-5 space-y-4">{terms.map(([Icon,title,body])=><div key={title} className="flex gap-3"><Icon size={18} className="mt-0.5 shrink-0 text-slate-500"/><div><h3 className="text-sm font-semibold">{title}</h3><p className="mt-1 text-xs leading-5 text-slate-600">{body}</p></div></div>)}</div></Card><Card className="border-l-4 border-l-amber-500 p-6"><div className="flex items-center gap-3"><LockKeyhole className="text-amber-700"/><h2 className="font-semibold">Privacy reminder</h2></div><p className="mt-3 text-sm leading-6 text-slate-600">Include only information needed for the assessment. LawGuard redacts several common identifiers, but automated redaction cannot guarantee anonymity. Do not publish case exports without authorised privacy review.</p></Card></div>
    </div>
  </>;
}
