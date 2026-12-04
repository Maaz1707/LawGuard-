"use client";

import { useCallback, useEffect, useState } from "react";
import { PageHeader } from "@/components/app-shell";
import { Badge, Button, Card, Input } from "@/components/ui";
import { api } from "@/lib/api";

type Mapping = {
  ipc_section: string;
  bns_section: string;
  mapping_relationship: string;
  effective_date: string;
  source_reference: string;
  relevant_changes: string;
  review_status: string;
};

const PAGE_SIZE = 100;

export default function MappingReview() {
  const [items, setItems] = useState<Mapping[]>([]);
  const [selected, setSelected] = useState<Mapping | null>(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("needs_revision");
  const [evidence, setEvidence] = useState("official-source:review-required");
  const [notes, setNotes] = useState("");
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    const response = await api<{ items: Mapping[]; total: number }>(
      `/mappings/candidates?page=${page}&page_size=${PAGE_SIZE}`,
    );
    setItems(response.items);
    setTotal(response.total);
    setSelected((current) => current ?? response.items[0] ?? null);
  }, [page]);

  useEffect(() => {
    load().catch((error) => setMessage(error.message));
  }, [load]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!selected) return;
    try {
      const response = await api<{ status: string }>("/mappings/reviews", {
        method: "POST",
        body: JSON.stringify({
          ipc_section: selected.ipc_section,
          bns_section: selected.bns_section,
          status,
          evidence_reference: evidence,
          notes,
        }),
      });
      setMessage(`Review recorded as ${response.status}.`);
      await load();
    } catch (error) {
      setMessage((error as Error).message);
    }
  }

  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));
  return (
    <>
      <PageHeader eyebrow="Official correspondence review" title="Mapping review workspace" description="All 505 source pairs remain candidates. Legal validation requires a recorded qualified-reviewer reference and evidence." />
      {message && <p className="mb-4 border-l-4 border-blue-600 bg-blue-50 p-3 text-sm">{message}</p>}
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <Card className="overflow-auto">
          <div className="flex items-center justify-between border-b p-3 text-sm">
            <span>{total} candidate pairs · page {page} of {pageCount}</span>
            <div className="flex gap-2">
              <Button type="button" disabled={page === 1} onClick={() => setPage((value) => value - 1)}>Previous</Button>
              <Button type="button" disabled={page >= pageCount} onClick={() => setPage((value) => value + 1)}>Next</Button>
            </div>
          </div>
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-slate-100"><tr><th className="p-3">IPC</th><th>BNS</th><th>Relationship</th><th>Status</th><th /></tr></thead>
            <tbody>{items.map((mapping) => <tr key={`${mapping.ipc_section}-${mapping.bns_section}`} className="border-t">
              <td className="p-3">{mapping.ipc_section}</td><td>{mapping.bns_section}</td><td>{mapping.mapping_relationship}</td>
              <td><Badge>{mapping.review_status}</Badge></td>
              <td><button className="text-blue-700 underline" onClick={() => setSelected(mapping)}>Review</button></td>
            </tr>)}</tbody>
          </table>
        </Card>
        <Card className="h-fit p-6">
          {selected ? <>
            <h2 className="font-semibold">IPC {selected.ipc_section} → BNS {selected.bns_section}</h2>
            <p className="mt-2 text-sm text-slate-600">{selected.relevant_changes}</p>
            <a href={selected.source_reference} target="_blank" rel="noreferrer" className="mt-2 block break-all text-xs text-blue-700 underline">Inspect official source</a>
            <form className="mt-5 space-y-4" onSubmit={submit}>
              <label className="block text-sm font-medium">Decision<select className="mt-2 w-full border p-2" value={status} onChange={(event) => setStatus(event.target.value)}><option value="needs_revision">Needs revision</option><option value="rejected">Rejected</option><option value="legally_validated">Legally validated (qualified accounts only)</option></select></label>
              <label className="block text-sm font-medium">Evidence reference<Input className="mt-2" value={evidence} onChange={(event) => setEvidence(event.target.value)} minLength={10} required /></label>
              <label className="block text-sm font-medium">Notes<textarea className="mt-2 min-h-28 w-full border p-2" value={notes} onChange={(event) => setNotes(event.target.value)} /></label>
              <Button>Record review</Button>
            </form>
          </> : <p>Select a mapping.</p>}
        </Card>
      </div>
    </>
  );
}
