"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  ArrowRight, BookOpen, Check, CheckCircle2, CircleHelp, Download, ExternalLink,
  FileText, FolderOpen, Info, LockKeyhole, MessageSquareText, Search, ShieldAlert,
} from "lucide-react";
import { api } from "@/lib/api";
import { Badge, Button, Card, Input, Spinner, Textarea } from "@/components/ui";
import { PageHeader } from "@/components/app-shell";

type Prediction = { ipc_label: string; calibrated_probability?: number; uncertainty_state?: string };
type Mapping = { ipc_section: string; bns_section: string; mapping_relationship: string; human_review_status: string };
type Statute = { title?:string; temporal?:{status:string}; reading_assistance?:{missing_information:string[];exception_assessment:string;exceptions?:Array<{text:string}>;reading_hints:Array<{key:string;status:string;evidence?:Array<{text:string}>}>}; document_id: string; code: string; section: string; text?: string; explanation: string; source_reference: string; citation_verified?: boolean };
type Question = { question_id: string; question: string; priority: number; gap_key?: string };
type Result = {
  analysis_id: string;
  model: { model_id: string; target_legal_code: string };
  ipc_model_predictions: Prediction[];
  candidate_bns_mappings: Mapping[];
  legally_reviewed_bns_recommendations: unknown[];
  uncertainty_decision: { decision: string; reasons: string[] };
  retrieved_statutes: Statute[];
  independent_statutory_suggestions?: Statute[];
  clarification_questions: Question[];
  structured_allegations?: { events?: Array<{ span: { text: string } }>; missing_information?: string[] };
  language_assessment?: { language: string; serving_model_compatible: boolean; action: string };
};

const demos = {
  incomplete: {
    title: "SYNTHETIC DEMO — Threat with missing details",
    date: "",
    narrative: "This is a synthetic demonstration. During a disagreement, one person allegedly threatened another person with serious harm. The location and exact date are not provided.",
  },
  dated: {
    title: "SYNTHETIC DEMO — Threat and alleged injury",
    date: "2024-06-15",
    narrative: "This is a synthetic demonstration. On 15 June 2024, a person allegedly threatened the complainant at Mumbai and caused physical injury during a dispute. The exact weapon and medical treatment are not known.",
  },
};

const decisionCopy: Record<string, { title: string; body: string }> = {
  CANDIDATE_FOR_REVIEW: { title: "Potential laws found", body: "The assessment found provisions that may help a qualified reviewer examine this situation." },
  REQUEST_CLARIFICATION: { title: "A few details would improve this assessment", body: "Answer the neutral questions below, then update the assessment." },
  ABSTAIN: { title: "LawGuard cannot assess this input reliably", body: "The active model has paused instead of returning an unsupported result." },
  QUALIFIED_REVIEW_REQUIRED: { title: "Expert review is required", body: "The available information is not enough for a legally reviewed recommendation." },
};

function sectionNumber(label: string) { return label.match(/\b(\d+[A-Z]?)\b/i)?.[1] || label; }
function cleanTitle(text?: string) { return (text || "Official title unavailable").replace(/^\d+[A-Z]?\.\s*/, "").replace(/\.$/, ""); }
function readableReason(reason: string) {
  return reason.replaceAll("IPC", "the active law-classification model").replaceAll("BNS", "Bharatiya Nyaya Sanhita").replaceAll("_", " ");
}

export default function Analyse() {
  const [title, setTitle] = useState("New case assessment");
  const [narrative, setNarrative] = useState("");
  const [eventDate, setEventDate] = useState("");
  const [language, setLanguage] = useState("en");
  const [busy, setBusy] = useState(false);
  const [clarifying, setClarifying] = useState(false);
  const [submittingReview, setSubmittingReview] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [caseId, setCaseId] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});

  const situationSummary = useMemo(() => {
    const event = result?.structured_allegations?.events?.[0]?.span.text;
    return event || (narrative.length > 280 ? `${narrative.slice(0, 277)}…` : narrative);
  }, [result, narrative]);

  function loadDemo(kind: keyof typeof demos) {
    const demo = demos[kind];
    setTitle(demo.title); setNarrative(demo.narrative); setEventDate(demo.date); setLanguage("en");
    setResult(null); setCaseId(""); setMessage("Synthetic demonstration loaded. Review it before analysing.");
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setMessage(""); setResult(null); setAnswers({});
    try {
      const created = await api<{ id: string }>("/cases", { method: "POST", body: JSON.stringify({ title, narrative, event_date: eventDate || null, language }) });
      setCaseId(created.id);
      setResult(await api<Result>(`/cases/${created.id}/analyze`, { method: "POST" }));
      setMessage("Assessment saved securely in My cases.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The assessment could not be completed."); } finally { setBusy(false); }
  }

  async function updateWithClarifications() {
    if (!result || !caseId) return;
    const completed = result.clarification_questions.filter((question) => answers[question.question_id]?.trim());
    if (!completed.length) { setError("Please answer at least one clarification question."); return; }
    setClarifying(true); setError(""); setMessage("");
    try {
      const session = await api<{ id: string }>(`/cases/${caseId}/clarifications`, { method: "POST" });
      for (const question of completed) {
        await api(`/clarifications/${session.id}/responses`, { method: "POST", body: JSON.stringify({ question_id: question.question_id, response: answers[question.question_id].trim() }) });
      }
      const additions = completed.map((question) => answers[question.question_id].trim()).join(". ");
      const updatedNarrative = `${narrative}\n\nAdditional factual information supplied during clarification: ${additions}.`;
      await api(`/cases/${caseId}`, { method: "PATCH", body: JSON.stringify({ narrative: updatedNarrative }) });
      setNarrative(updatedNarrative);
      setResult(await api<Result>(`/cases/${caseId}/analyze`, { method: "POST" }));
      setAnswers({}); setMessage("Your answers were saved and the assessment was updated.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The clarification could not be saved."); } finally { setClarifying(false); }
  }

  function downloadSummary() {
    if (!result) return;
    const lines = [
      "LAWGUARD CASE ASSESSMENT SUMMARY", "Decision-support only — not legal advice", "",
      `Case: ${title}`, `Event date: ${eventDate || "Not provided"}`, `Language: ${language}`, "",
      "SITUATION SUMMARY", situationSummary, "", "POTENTIALLY RELEVANT IPC PROVISIONS",
      ...result.ipc_model_predictions.map((item) => `- IPC ${sectionNumber(item.ipc_label)} — model-supported candidate; expert review required`), "",
      "CANDIDATE BNS CORRESPONDENCE (NOT LEGALLY APPROVED)",
      ...result.candidate_bns_mappings.map((item) => `- IPC ${item.ipc_section} → BNS ${item.bns_section} (${item.mapping_relationship}; ${item.human_review_status})`), "",
      "INFORMATION STILL NEEDED", ...result.clarification_questions.map((item) => `- ${item.question}`), "",
      "OFFICIAL SOURCES", ...result.retrieved_statutes.map((item) => `- ${item.code} section ${item.section}: ${item.source_reference}`), "",
      "INDEPENDENT STATUTORY REFERENCES (UNREVIEWED; SEPARATE FROM MODEL PREDICTIONS)",
      ...(result.independent_statutory_suggestions || []).map(item=>`- ${item.code} ${item.section}: ${item.source_reference}; current applicability requires qualified review`), "",
      "NEXT STEP", "Have a qualified legal professional review the original facts, dates, statutory wording and current law before relying on this assessment.", "",
      `Saved case ID: ${caseId}`, `Analysis ID: ${result.analysis_id}`,
    ];
    const url = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" }));
    const link = document.createElement("a"); link.href = url; link.download = `lawguard-${caseId.slice(0, 8)}-summary.txt`; link.click(); URL.revokeObjectURL(url);
  }

  async function requestExpertReview() {
    if (!caseId) return;
    setSubmittingReview(true); setError("");
    try {
      await api(`/cases/${caseId}`, { method: "PATCH", body: JSON.stringify({ status: "submitted_for_review" }) });
      setMessage("Assessment submitted to the authorised expert review queue.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The review request could not be submitted."); }
    finally { setSubmittingReview(false); }
  }

  const decision = result ? (decisionCopy[result.uncertainty_decision.decision] || decisionCopy.QUALIFIED_REVIEW_REQUIRED) : null;
  return <>
    <PageHeader eyebrow="New analysis" title="Describe the situation" description="Use everyday language. LawGuard will save the case, identify potentially relevant provisions and show where more information or expert review is needed." />

    <div className="mb-7 grid grid-cols-2 gap-2 rounded-xl border border-slate-200 bg-white p-2 md:grid-cols-4">{["1 · Describe", "2 · Analyse", "3 · Clarify", "4 · Next steps"].map((step,index) => <div key={step} className={`rounded-lg px-3 py-2.5 text-center text-xs font-bold ${index === 0 && !result || index === 1 && busy || index >= 1 && result ? "bg-blue-50 text-blue-800" : "text-slate-600"}`}>{step}</div>)}</div>

    {message && <p role="status" className="mb-5 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900"><CheckCircle2 size={17}/>{message}</p>}
    {error && <p role="alert" className="mb-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}

    <div className={`grid gap-7 ${result ? "xl:grid-cols-[360px_1fr]" : "xl:grid-cols-[520px_1fr]"}`}>
      <Card className="h-fit p-6">
        <div className="mb-5 rounded-xl border border-blue-100 bg-blue-50 p-4"><p className="text-xs font-bold uppercase tracking-wider text-blue-800">Try a safe demonstration</p><p className="mt-1 text-xs leading-5 text-blue-900">These examples are synthetic and contain no real person’s information.</p><div className="mt-3 flex flex-wrap gap-2"><button type="button" onClick={() => loadDemo("dated")} className="rounded-lg border border-blue-300 bg-white px-3 py-2 text-xs font-semibold text-blue-800 hover:bg-blue-100">Complete example</button><button type="button" onClick={() => loadDemo("incomplete")} className="rounded-lg border border-blue-300 bg-white px-3 py-2 text-xs font-semibold text-blue-800 hover:bg-blue-100">Missing-details example</button></div></div>
        <form onSubmit={submit} className="space-y-5">
          <label className="block text-sm font-semibold">Case name<Input className="mt-2" value={title} onChange={(event) => setTitle(event.target.value)} required /><span className="mt-1.5 block text-xs font-normal text-slate-500">Use a neutral name that does not reveal sensitive identities.</span></label>
          <label className="block text-sm font-semibold">Language<select className="mt-2 min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm focus:border-blue-600 focus:ring-4 focus:ring-blue-100" value={language} onChange={(event) => setLanguage(event.target.value)}><option value="en">English — full model assessment</option><option value="hi">Hindi — identification and safe pause</option><option value="mr">Marathi — identification and safe pause</option></select>{language !== "en" && <span className="mt-2 block rounded-lg bg-amber-50 p-2 text-xs font-normal leading-5 text-amber-900">The current classifier is validated only for English. Hindi and Marathi input is preserved, identified and paused for qualified review; no translated prediction is claimed.</span>}</label>
          <label className="block text-sm font-semibold">When did it happen? <span className="font-normal text-slate-500">(if known)</span><Input className="mt-2" type="date" value={eventDate} onChange={(event) => setEventDate(event.target.value)} /></label>
          <label className="block text-sm font-semibold">What happened?<Textarea className="mt-2 min-h-56" value={narrative} onChange={(event) => setNarrative(event.target.value)} minLength={30} required placeholder="Describe what is alleged to have happened, where it happened, the order of events and any important supporting information." /><span className="mt-1.5 block text-xs font-normal text-slate-500">At least 30 characters. Describe allegations neutrally; do not include unnecessary identifiers.</span></label>
          <div className="flex gap-3 rounded-lg bg-slate-50 p-3 text-xs leading-5 text-slate-600"><LockKeyhole size={17} className="mt-0.5 shrink-0 text-slate-700"/><span>LawGuard redacts common contact and identity details before model processing. Redaction is not a guarantee of anonymisation.</span></div>
          <Button className="w-full bg-blue-700 hover:bg-blue-800" disabled={busy || narrative.trim().length < 30}>{busy ? <><Spinner/> Analysing securely…</> : <>Analyse situation <ArrowRight size={17}/></>}</Button>
        </form>
      </Card>

      <section aria-live="polite" className="min-w-0">
        {!result && !busy && <Card className="grid min-h-[520px] place-items-center border-dashed bg-white/70 p-10 text-center"><div><span className="mx-auto grid size-14 place-items-center rounded-2xl bg-slate-100 text-slate-500"><Search size={27}/></span><h2 className="mt-5 text-lg font-semibold">Your assessment will appear here</h2><p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">You will see a simple situation summary, potentially relevant laws, missing information, official references and responsible next steps.</p></div></Card>}
        {busy && <Card className="grid min-h-[520px] place-items-center p-10 text-center"><div><Spinner/><h2 className="mt-4 font-semibold">Reviewing the situation</h2><p className="mt-2 text-sm text-slate-500">Running the local model, checking official sources and looking for important information gaps…</p></div></Card>}
        {result && <div className="space-y-5">
          <Card className="overflow-hidden"><div className="border-b border-slate-200 bg-[#071a2e] p-6 text-white"><div className="flex flex-wrap items-start justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-cyan-300">Assessment status</p><h2 className="mt-2 text-2xl font-semibold">{decision?.title}</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">{decision?.body}</p></div><Badge className="bg-amber-100 text-amber-950">Not a legal conclusion</Badge></div></div><div className="flex flex-wrap gap-3 p-4"><Button type="button" onClick={downloadSummary} className="bg-blue-700 hover:bg-blue-800"><Download size={16}/> Download summary</Button><Link href="/workspace/cases" className="inline-flex min-h-11 items-center gap-2 rounded-lg border border-slate-300 px-4 text-sm font-semibold hover:bg-slate-50"><FolderOpen size={16}/> View saved case</Link></div></Card>

          <Card className="p-6"><div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-xl bg-blue-50 text-blue-700"><MessageSquareText size={20}/></span><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Situation summary</p><h2 className="font-semibold">What LawGuard understood</h2></div></div><p className="mt-5 rounded-xl bg-slate-50 p-4 text-sm leading-7 text-slate-700">{situationSummary}</p><p className="mt-3 flex gap-2 text-xs leading-5 text-slate-500"><Info size={15} className="mt-0.5 shrink-0"/>This is a summary of allegations supplied to the system, not an independently established fact.</p></Card>

          <Card className="p-6"><div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-xl bg-teal-50 text-teal-700"><BookOpen size={20}/></span><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Potentially relevant laws</p><h2 className="font-semibold">IPC provisions suggested for review</h2></div></div>{result.ipc_model_predictions.length ? <div className="mt-5 space-y-4">{result.ipc_model_predictions.map((prediction) => {
            const section = sectionNumber(prediction.ipc_label); const source = result.retrieved_statutes.find((item) => item.code === "IPC" && item.section === section);
            return <article key={prediction.ipc_label} className="rounded-xl border border-slate-200 p-5"><div className="flex flex-wrap items-center justify-between gap-3"><h3 className="text-lg font-semibold text-[#071a2e]">IPC section {section}</h3><Badge className="bg-blue-50 text-blue-800">Model-supported candidate</Badge></div><div className="mt-4 grid gap-4 md:grid-cols-2"><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">What it means in simple terms</p><p className="mt-2 text-sm leading-6 text-slate-700">The official title describes this provision as “{cleanTitle(source?.text)}”. The exact legal elements still require expert interpretation.</p></div><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Why it may be relevant</p><p className="mt-2 text-sm leading-6 text-slate-700">Language in the situation matched patterns learned for this IPC provision. That statistical match does not prove that the provision applies.</p></div></div>{source && <a href={source.source_reference} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-blue-700 hover:underline">Open official statutory source <ExternalLink size={14}/></a>}</article>;
          })}</div> : <div className="mt-5 rounded-xl bg-amber-50 p-4 text-sm leading-6 text-amber-950">No model-supported IPC provision is available for this input. This commonly occurs when the language is not compatible with the current English model or the evidence is insufficient.</div>}</Card>

          <Card className="p-6"><div className="flex items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Current-law correspondence</p><h2 className="mt-1 font-semibold">Candidate BNS provisions</h2></div><Badge className="bg-amber-100 text-amber-950">Unreviewed</Badge></div><p className="mt-3 text-sm leading-6 text-slate-600">Official correspondence can help a professional research current law, but it does not mean that the IPC and BNS provisions are legally equivalent.</p>{result.candidate_bns_mappings.length ? <div className="mt-4 grid gap-3 sm:grid-cols-2">{result.candidate_bns_mappings.map((mapping,index) => <div key={`${mapping.ipc_section}-${mapping.bns_section}-${index}`} className="rounded-xl border border-amber-200 bg-amber-50 p-4"><p className="font-semibold">IPC {mapping.ipc_section} → BNS {mapping.bns_section}</p><p className="mt-1 text-xs capitalize text-amber-900">{mapping.mapping_relationship.replaceAll("_", " ")} · {mapping.human_review_status.replaceAll("_", " ")}</p></div>)}</div> : <p className="mt-4 text-sm text-slate-500">No candidate BNS correspondence is available for this assessment.</p>}<div className="mt-4 flex gap-2 rounded-lg border-l-4 border-amber-500 bg-amber-50 p-3 text-sm text-amber-950"><ShieldAlert size={17} className="mt-0.5 shrink-0"/>No legally reviewed BNS recommendation is available in the current verified system state.</div></Card>

          {!!result.independent_statutory_suggestions?.length && <Card className="p-6"><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Separate statutory search</p><h2 className="mt-1 font-semibold">Additional legal references to discuss with a professional</h2><p className="mt-3 text-sm leading-6 text-slate-600">These references come from independent IPC and BNS text searches. They are not model predictions, confirmed offences or legally reviewed recommendations. Missing facts and possible exceptions require review.</p><div className="mt-4 space-y-3">{result.independent_statutory_suggestions.map(item=><details key={item.document_id} className="rounded-lg border border-slate-200 p-4"><summary className="cursor-pointer text-sm font-semibold">{item.code} {item.section} — {item.title || "Official reference"}</summary><p className="mt-3 whitespace-pre-wrap break-words text-sm leading-6">{item.text?.slice(0,900)}</p><p className="mt-3 text-xs text-amber-900">{item.temporal?.status.replaceAll("_"," ").toLowerCase()}</p><p className="mt-2 text-xs">Concepts needing more information: {item.reading_assistance?.missing_information.join(", ") || "A qualified reviewer must check the complete statutory requirements."}</p><ul className="mt-3 space-y-2 text-xs">{item.reading_assistance?.reading_hints.map(hint=><li key={hint.key}><b>{hint.key}:</b> {hint.status==="SUPPORTED_BY_ALLEGATION" ? "mentioned in your account" : hint.status==="CONTRADICTED_BY_AVAILABLE_INFORMATION" ? "denied in your account" : hint.status==="REQUIRES_QUALIFIED_INTERPRETATION" ? "conflicting or unclear account" : "more information needed"}{!!hint.evidence?.length && <span> — “{hint.evidence.map(e=>e.text).join("; ")}”</span>}</li>)}</ul><p className="mt-2 text-xs">These mentions are not a finding that a complete statutory condition is satisfied. Exceptions have not been found applicable.</p>{item.reading_assistance?.exceptions?.slice(0,2).map((exception,index)=><p key={index} className="mt-3 whitespace-pre-wrap break-words border-l-2 border-amber-300 pl-3 text-xs">Possible exception source excerpt (unreviewed): {exception.text.slice(0,400)}</p>)}<a className="mt-3 inline-block text-sm text-blue-700 underline" href={item.source_reference} target="_blank" rel="noreferrer">Read official source</a></details>)}</div></Card>}

          {result.clarification_questions.length > 0 && <Card className="p-6"><div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-xl bg-amber-50 text-amber-700"><CircleHelp size={20}/></span><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Information still needed</p><h2 className="font-semibold">Help LawGuard understand the situation</h2></div></div><p className="mt-3 text-sm leading-6 text-slate-600">Answer only what is known. “I don’t know” is a valid response, and the questions do not suggest a preferred answer.</p><div className="mt-5 space-y-4">{result.clarification_questions.map((question,index) => <label key={question.question_id} className="block rounded-xl border border-slate-200 p-4 text-sm font-semibold"><span className="mr-2 text-blue-700">{index+1}.</span>{question.question}<Textarea className="mt-3 min-h-24 font-normal" value={answers[question.question_id] || ""} onChange={(event) => setAnswers((current) => ({ ...current, [question.question_id]: event.target.value }))} placeholder="Enter the information if known" /></label>)}</div><Button type="button" className="mt-5 bg-blue-700 hover:bg-blue-800" onClick={updateWithClarifications} disabled={clarifying}>{clarifying ? <><Spinner/> Updating assessment…</> : <>Save answers and update assessment <ArrowRight size={16}/></>}</Button></Card>}

          <Card className="p-6"><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Recommended next steps</p><h2 className="mt-1 font-semibold">Use this assessment responsibly</h2><div className="mt-5 grid gap-3 md:grid-cols-3">{[[Check,"Check the details","Confirm dates, location, people and sequence against available records."],[FileText,"Keep the sources","Use the official links above when discussing the matter with a professional."],[ShieldAlert,"Request expert review","A qualified legal professional must decide applicability and next action."]].map(([Icon,titleText,body]) => { const ItemIcon = Icon as typeof Check; return <div key={String(titleText)} className="rounded-xl bg-slate-50 p-4"><ItemIcon size={18} className="text-blue-700"/><h3 className="mt-3 text-sm font-semibold">{String(titleText)}</h3><p className="mt-1 text-xs leading-5 text-slate-600">{String(body)}</p></div>; })}</div><Button type="button" onClick={requestExpertReview} disabled={submittingReview} className="mt-5 bg-slate-900 hover:bg-slate-700">{submittingReview ? <><Spinner/> Submitting…</> : <><ShieldAlert size={16}/> Submit for expert review</>}</Button></Card>

          <details className="rounded-xl border border-slate-200 bg-white"><summary className="cursor-pointer p-5 text-sm font-semibold">Technical details for authorised reviewers</summary><div className="border-t border-slate-200 p-5 text-xs leading-6 text-slate-600"><p><b>Model:</b> {result.model.model_id} ({result.model.target_legal_code} labels only)</p><p><b>Assessment ID:</b> {result.analysis_id}</p><p><b>Decision policy:</b> {result.uncertainty_decision.decision}</p><ul className="mt-2 list-disc pl-5">{result.uncertainty_decision.reasons.map((reason) => <li key={reason}>{readableReason(reason)}</li>)}</ul></div></details>
        </div>}
      </section>
    </div>
  </>;
}
