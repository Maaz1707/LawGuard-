"use client";

import { useState } from "react";
import { BookOpen, ExternalLink, Search } from "lucide-react";
import { api } from "@/lib/api";
import { Badge, Button, Card, EmptyState, Input, Spinner } from "@/components/ui";
import { PageHeader } from "@/components/app-shell";

type Item = { document_id:string; code:string; section:string; text:string; source_reference:string; review_status:string; explanation:string; citation_verified:boolean };

export default function ExploreLaws() {
  const [query,setQuery] = useState("");
  const [code,setCode] = useState("");
  const [items,setItems] = useState<Item[]>([]);
  const [searched,setSearched] = useState(false);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  async function search(event?: React.FormEvent) {
    event?.preventDefault();
    if (!query.trim()) return;
    setBusy(true); setError("");
    try { const response=await api<{items:Item[]}>(`/retrieval/search?q=${encodeURIComponent(query.trim())}${code ? `&code=${code}` : ""}&limit=25`); setItems(response.items); setSearched(true); }
    catch (cause) { setError((cause as Error).message); } finally { setBusy(false); }
  }
  return <>
    <PageHeader eyebrow="Explore laws" title="Search official legal sources" description="Search the locally indexed IPC and BNS source material by section number or wording. Search results are references for research, not a decision that a law applies." />
    <Card className="p-5 md:p-6"><form onSubmit={search} className="grid gap-3 md:grid-cols-[1fr_180px_auto]"><label className="sr-only" htmlFor="law-search">Search legal sources</label><Input id="law-search" value={query} onChange={(event)=>setQuery(event.target.value)} placeholder="Try ‘criminal intimidation’, ‘506’ or ‘dishonestly’"/><label className="sr-only" htmlFor="law-code">Legal code</label><select id="law-code" className="min-h-11 rounded-lg border border-slate-300 bg-white px-3 text-sm" value={code} onChange={(event)=>setCode(event.target.value)}><option value="">IPC and BNS</option><option value="IPC">IPC only</option><option value="BNS">BNS only</option></select><Button className="bg-blue-700 hover:bg-blue-800" disabled={!query.trim() || busy}>{busy ? <><Spinner/> Searching…</> : <><Search size={16}/> Search</>}</Button></form><p className="mt-3 text-xs text-slate-500">Sources are indexed locally. Official correspondence does not automatically mean legal equivalence.</p></Card>
    {error && <div className="mt-6"><EmptyState title="Search unavailable" body={error}/></div>}
    {!searched && !error && <div className="mt-6"><EmptyState title="Start with a section or phrase" body="LawGuard will return matching statutory entries with their official source links."/></div>}
    {searched && !items.length && <div className="mt-6"><EmptyState title="No matching source found" body="Try a different section number, shorter phrase or both legal codes."/></div>}
    <div className="mt-6 grid gap-4 lg:grid-cols-2">{items.map((item)=><Card key={item.document_id} className="p-5"><div className="flex items-start justify-between gap-3"><span className="grid size-10 place-items-center rounded-xl bg-blue-50 text-blue-700"><BookOpen size={19}/></span><div className="flex gap-2"><Badge>{item.code}</Badge><Badge className="bg-amber-50 text-amber-900">Reference only</Badge></div></div><h2 className="mt-5 text-lg font-semibold">{item.code} section {item.section}</h2><p className="mt-2 text-sm leading-6 text-slate-700">{item.text}</p><div className="mt-4 border-t border-slate-200 pt-4"><a href={item.source_reference} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-700 hover:underline">Open official source <ExternalLink size={14}/></a>{item.citation_verified && <p className="mt-2 text-xs text-emerald-700">Source link verified against the local knowledge index.</p>}</div></Card>)}</div>
  </>;
}
