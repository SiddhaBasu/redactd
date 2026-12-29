import { LegalPage, Section } from "../../components/Legal";

export const metadata = { title: "Licences — redactd" };

const link = (href: string, text: string) => <a className="link" href={href} rel="noreferrer">{text}</a>;

export default function Licences() {
  return (
    <LegalPage title="Licences" intro="redactd is built on open models, datasets, fonts and software. Thank you to their authors.">
      <Section title="Models">
        <ul className="list-disc space-y-1 pl-5">
          <li>{link("https://huggingface.co/knowledgator/gliner-pii-base-v1.0", "GLiNER PII base")} by Knowledgator, Apache License 2.0.</li>
          <li>The redactd model is fine-tuned from {link("https://huggingface.co/microsoft/deberta-v3-xsmall", "DeBERTa-v3-xsmall")} by Microsoft, MIT License.</li>
          <li>{link("https://huggingface.co/OpenMed/OpenMed-PII-SuperClinical-Small-44M-v1", "OpenMed PII")}, Apache License 2.0.</li>
        </ul>
      </Section>
      <Section title="Data used for training and testing">
        <ul className="list-disc space-y-1 pl-5">
          <li>{link("https://huggingface.co/datasets/nvidia/Nemotron-PII", "Nemotron-PII")} © NVIDIA Corporation, {link("https://creativecommons.org/licenses/by/4.0/", "CC BY 4.0")}. Labels were mapped to our categories.</li>
          <li>{link("https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual", "Gretel synthetic PII finance")} and {link("https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1", "Gretel PII masking")}, Apache License 2.0.</li>
        </ul>
      </Section>
      <Section title="Fonts and software">
        <p>{link("/font-licences.txt", "Font licences")} (SIL Open Font License 1.1) and {link("/third-party-notices.txt", "software notices")}.</p>
      </Section>
    </LegalPage>
  );
}
