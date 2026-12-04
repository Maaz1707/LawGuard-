# External Blockers

1. **Qualified legal review:** zero correspondence pairs, statutory rule sets and benchmark candidates have recorded qualified approval. Only a legitimate reviewer with an auditable qualification reference can resolve this.
2. **Privacy clearance:** 34,466 cleaned records triggered additional aggregate identifier patterns. Public release remains blocked pending authorised row-level review, licence confirmation and release approval.
3. **Transformer compute:** this host has 3 CPUs, about 9.7 GiB RAM and no GPU. Full InLegalBERT fine-tuning was not attempted. No metrics or checkpoint are claimed. Executable Colab and Kaggle notebooks are present, but restricted data must not be uploaded without authorisation.
4. **Speech model:** no verified local speech-to-text model is installed. Audio validation works and processing explicitly abstains.
5. **Translation validation:** Hindi, Marathi and Hinglish detection/gating exists, but no authorised translation service or validated multilingual classifier is configured; the IPC model abstains on incompatible inputs.
6. **Public deployment:** publication of sensitive data or case content is not authorised. Cloud credentials and a privacy-approved deployment target were not supplied.
7. **Container runtime on this host:** the backend image built, but rootless Docker uses VFS and needed another full writable 852 MB copy at run time, exhausting disk. Native local deployment and browser execution passed; Compose runtime verification is therefore incomplete on this machine.
8. **Shared visual-browser bridge:** initialisation returned `the gaas-browser node_repl sandbox cannot be disabled`. Chromium through Playwright was available and passed four journeys.
