"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, CircleHelp, FileSearch, FolderOpen, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { Card, EmptyState } from "@/components/ui";
import { PageHeader } from "@/components/app-shell";

type Dashboard = { authorized_case_count:number; pending_reviews:number; active_clarifications:number; abstention_count:number; model_version:string; knowledge_version:string; system_health:string };
const actions = [
  [FileSearch, "Start a new analysis", "Describe a situation and explore potentially relevant laws.", "/workspace/analyse", "Start analysis"],
  [FolderOpen, "Continue a saved case", "Review prior assessments, documents and timelines.", "/workspace/cases", "Open my cases"],
  [BookOpen, "Explore statutory sources", "Search the local IPC and BNS source index.", "/workspace/mappings", "Explore laws"],
] as const;

export default function DashboardPage() {
  const [data,setData] = useState<Dashboard|null>(null);
  const [error,setError] = useState("");
  useEffect(() => { api<Dashboard>("/dashboard").then(setData).catch((cause) => setError(cause.message)); }, []);
  return <>
    <PageHeader eyebrow="Home" title="What would you like to do?" description="Start with a situation, continue a saved case or look up official legal sources. LawGuard keeps every assessment clearly labelled as decision support." />
    {error && <EmptyState title="Home is temporarily unavailable" body={error}/>}
    <div className="grid gap-5 lg:grid-cols-3">{actions.map(([Icon,title,body,href,cta]) => <Card key={href} className="group flex min-h-60 flex-col p-6 hover:border-blue-300 hover:shadow-lg"><span className="grid size-11 place-items-center rounded-xl bg-blue-50 text-blue-700"><Icon size={21}/></span><h2 className="mt-6 text-lg font-semibold">{title}</h2><p className="mt-2 flex-1 text-sm leading-6 text-slate-600">{body}</p><Link href={href} className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-blue-700">{cta} <ArrowRight size={16} className="transition-transform group-hover:translate-x-1"/></Link></Card>)}</div>

    <div className="mt-7 grid gap-6 xl:grid-cols-[1.25fr_.75fr]">
      <Card className="p-6"><div className="flex items-center justify-between"><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Your workspace</p><h2 className="mt-1 font-semibold">Activity at a glance</h2></div><span className={`size-2.5 rounded-full ${data?.system_health === "healthy" ? "bg-emerald-500" : "bg-amber-500"}`} title="System health"/></div><div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-4">{[["Saved cases",data?.authorized_case_count],["Awaiting review",data?.pending_reviews],["Open questions",data?.active_clarifications],["Safe pauses",data?.abstention_count]].map(([label,value]) => <div key={String(label)} className="rounded-xl bg-slate-50 p-4"><p className="text-2xl font-semibold text-[#071a2e]">{data ? value : "—"}</p><p className="mt-1 text-xs text-slate-500">{label}</p></div>)}</div><p className="mt-5 text-xs leading-5 text-slate-500">Counts include only cases and review work that your account is authorised to access.</p></Card>
      <Card className="border-l-4 border-l-amber-500 p-6"><div className="flex items-center gap-3"><ShieldCheck className="text-amber-700"/><h2 className="font-semibold">Important boundary</h2></div><p className="mt-4 text-sm leading-6 text-slate-600">LawGuard can suggest provisions for review, but it cannot decide guilt or provide a final legal opinion. There are currently no legally approved IPC–BNS mappings in the verified system state.</p><Link href="/workspace/help" className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-blue-700"><CircleHelp size={16}/> How to read an assessment</Link></Card>
    </div>
  </>;
}
