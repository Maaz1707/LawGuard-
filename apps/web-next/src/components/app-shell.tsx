"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity, BookOpen, CircleHelp, ClipboardCheck, Database, FileSearch, FlaskConical,
  FolderOpen, Gavel, Home, ListChecks, LogOut, Menu, Network, ScrollText, Settings,
  ShieldCheck, Users, X,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { Protected, useAuth } from "@/components/auth-provider";
import { cn } from "@/lib/cn";

type NavItem = readonly [string, string, typeof Home];
const primary: NavItem[] = [
  ["Home", "/workspace", Home], ["New analysis", "/workspace/analyse", FileSearch],
  ["My cases", "/workspace/cases", FolderOpen], ["Explore laws", "/workspace/mappings", BookOpen],
  ["Help", "/workspace/help", CircleHelp],
];
const reviewTools: NavItem[] = [
  ["Case review", "/workspace/reviews", ClipboardCheck], ["Mapping review", "/workspace/mapping-review", ListChecks],
  ["Statutory rules", "/workspace/rules", Gavel], ["Benchmark review", "/workspace/benchmark", ListChecks],
];
const researchTools: NavItem[] = [
  ["Research Lab", "/workspace/research", FlaskConical], ["Dataset explorer", "/workspace/datasets", Database],
  ["Model registry", "/workspace/models", Activity], ["Knowledge graph", "/workspace/knowledge", Network],
  ["Methodology", "/workspace/methodology", BookOpen],
];
const adminTools: NavItem[] = [["Administration", "/workspace/admin", Users], ["Audit log", "/workspace/audit", ScrollText], ["Settings", "/workspace/settings", Settings]];

function NavGroup({ label, items, path, close }: { label?: string; items: NavItem[]; path: string; close: () => void }) {
  if (!items.length) return null;
  return <div className="mb-5">{label && <p className="mb-2 px-3 text-[10px] font-bold uppercase tracking-[.18em] text-slate-500">{label}</p>}{items.map(([text,href,Icon]) => {
    const active = path === href;
    return <Link key={href} href={href} onClick={close} className={cn("mb-1 flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium", active ? "bg-white/10 text-white shadow-inner" : "text-slate-400 hover:bg-white/5 hover:text-slate-100")}><Icon size={17}/>{text}</Link>;
  })}</div>;
}

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const canReview = user?.role === "reviewer" || user?.role === "admin";
  const canResearch = user?.role === "researcher" || user?.role === "admin";
  const isAdmin = user?.role === "admin";
  return <Protected><div className="min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
    <button className="fixed left-4 top-4 z-50 rounded-lg bg-[#071a2e] p-2.5 text-white shadow-lg lg:hidden" onClick={() => setOpen(!open)} aria-label="Toggle navigation">{open ? <X/> : <Menu/>}</button>
    {open && <button className="fixed inset-0 z-30 bg-slate-950/45 lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation" />}
    <aside className={cn("fixed inset-y-0 left-0 z-40 flex w-[248px] flex-col bg-[#071a2e] text-slate-200 transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0", open ? "translate-x-0" : "-translate-x-full")}>
      <div className="border-b border-white/10 px-5 py-5"><Link href="/workspace" className="flex items-center gap-3"><span className="grid size-9 place-items-center rounded-lg bg-blue-600 text-white"><ShieldCheck size={20}/></span><div><span className="block font-bold tracking-tight">LawGuard</span><span className="text-[11px] text-slate-500">Legal decision support</span></div></Link></div>
      <nav className="flex-1 overflow-y-auto p-3 pt-5" aria-label="Workspace navigation">
        <NavGroup items={primary} path={path} close={() => setOpen(false)} />
        {canReview && <NavGroup label="Expert review" items={reviewTools} path={path} close={() => setOpen(false)} />}
        {canResearch && <NavGroup label="Research" items={researchTools} path={path} close={() => setOpen(false)} />}
        {isAdmin && <NavGroup label="System" items={adminTools} path={path} close={() => setOpen(false)} />}
      </nav>
      <div className="border-t border-white/10 p-4"><p className="truncate text-sm font-semibold text-white">{user?.display_name}</p><p className="mt-0.5 text-xs capitalize text-slate-500">{user?.role} account</p><button onClick={logout} className="mt-4 flex items-center gap-2 text-sm text-slate-400 hover:text-white"><LogOut size={16}/> Sign out</button></div>
    </aside>
    <main className="min-w-0 bg-[#f5f7fa]"><div className="mx-auto max-w-[1380px] p-5 pt-20 md:p-8 lg:p-10">{children}</div></main>
  </div></Protected>;
}

export function PageHeader({ eyebrow, title, description, actions }: { eyebrow?: string; title: string; description: string; actions?: ReactNode }) {
  return <header className="mb-8 flex flex-col justify-between gap-5 border-b border-slate-200 pb-7 md:flex-row md:items-end"><div>{eyebrow && <p className="mb-2 text-xs font-bold uppercase tracking-[.18em] text-blue-700">{eyebrow}</p>}<h1 className="text-3xl font-semibold tracking-[-.025em] text-[#071a2e] md:text-4xl">{title}</h1><p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 md:text-base">{description}</p></div>{actions}</header>;
}
