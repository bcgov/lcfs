/**
 * Accessibility checks for the per-EOC request for additional information
 * (#5545): the IDIR request action, the proponent's open EOC, its files,
 * and the request history.
 *
 * As in accessibility.test.tsx, colour contrast is off because jsdom does
 * not paint, and these are a floor, not a substitute for a keyboard and
 * screen reader pass.
 */
import "react";
import { describe, expect, vi, beforeEach } from "vite-plus/test";
import axe from "axe-core";
import type { ReactNode } from "react";

import { EOCInformationRequestAction } from "../components/EOCInformationRequestAction";
import { EOCInformationRequestSection } from "../components/EOCInformationRequestSection";
import { EOCInformationRequestDocuments } from "../components/EOCInformationRequestDocuments";
import { EOCInformationRequestHistory } from "../components/EOCInformationRequestHistory";
import type { EvidenceRequirement } from "../components/EvidenceRequirementCard";
import type { EocInformationRequest } from "@/hooks/useInitiativeAgreements";
import { test } from "@/tests/utils/fixtures";
import type { ProviderValue, TestRender } from "@/tests/utils/fixtures";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string, options?: Record<string, unknown>) =>
      options?.number !== undefined ? `${key} ${options.number}` : key,
  }),
}));

const mutation = () => ({
  mutate: vi.fn(),
  mutateAsync: vi.fn(),
  isPending: false,
});
vi.mock("@/hooks/useInitiativeAgreements", () => ({
  useRequestEocInformation: () => mutation(),
  useSaveEocInformationResponse: () => mutation(),
  useSubmitEocInformationResponse: () => mutation(),
  useDownloadEocInformationDocument: () => mutation(),
  useUploadEocInformationDocument: () => mutation(),
  useRenameEocInformationDocument: () => mutation(),
  useDeleteEocInformationDocument: () => mutation(),
}));

vi.mock("react-quill", () => ({
  default: ({ value, readOnly }: { value: string; readOnly?: boolean }) => (
    <textarea
      aria-label="Evidence response"
      value={value}
      readOnly={readOnly}
      onChange={() => undefined}
    />
  ),
}));

const response = {
  summaryOfWorkCompleted: "<p>Work completed</p>",
  howEvidenceMeetsAgreementRequirements: "<p>How it meets</p>",
  exceptionsLimitationsAndContext: "<p>None</p>",
};

const openRequest: EocInformationRequest = {
  id: 41,
  submissionId: 7,
  evidenceRequirementId: 11,
  requirementNumber: 1,
  requirementTitle: "Commissioning report",
  status: "Requested",
  missingInformation: "<p>Please add the commissioning report</p>",
  requestedAt: "2026-11-20T18:00:00Z",
  requestedBy: "IDIR analyst",
  response,
  documents: [
    {
      documentId: 5,
      fileName: "report.pdf",
      displayName: "report.pdf",
      fileSize: 2048,
      mimeType: "application/pdf",
      canChange: true,
    },
  ],
  canEdit: true,
  canSubmit: true,
};

const answeredRequest: EocInformationRequest = {
  ...openRequest,
  id: 40,
  status: "Submitted",
  submittedAt: "2026-11-21T18:00:00Z",
  submittedBy: "BCeID signer",
  documents: [{ ...openRequest.documents[0], canChange: false }],
  canEdit: false,
  canSubmit: false,
};

const requirement: EvidenceRequirement = {
  evidenceRequirementId: 11,
  requirementNumber: 1,
  title: "Commissioning report",
  description: "Commissioning report",
  reviewOutcome: "Information requested",
  missingInformation: "<p>Please add the commissioning report</p>",
  reviewNotes: null,
  analystReview: null,
};

const check = async (
  ui: ReactNode,
  render: TestRender,
  app: readonly ProviderValue[],
) => {
  const { container } = render(ui, app);
  const results = await axe.run(container, {
    rules: {
      "color-contrast": { enabled: false },
      region: { enabled: false },
      "page-has-heading-one": { enabled: false },
    },
  });
  return results.violations.flatMap((violation) =>
    violation.nodes.map(
      (node) => `${violation.id} [${node.html?.slice(0, 70)}]`,
    ),
  );
};

describe("EOC request for additional information accessibility", () => {
  beforeEach(() => vi.clearAllMocks());

  test("the IDIR request action has no violations", async ({ render, app }) => {
    expect(
      await check(
        <EOCInformationRequestAction
          designatedActionId={3}
          requirement={requirement}
          eoc={{ informationRequestAvailable: true, informationRequests: [] }}
          canRequest
        />,
        render,
        app,
      ),
    ).toEqual([]);
  });

  test("the open request after it was raised has no violations", async ({
    render,
    app,
  }) => {
    expect(
      await check(
        <EOCInformationRequestAction
          designatedActionId={3}
          requirement={requirement}
          eoc={{
            informationRequestAvailable: true,
            informationRequests: [openRequest],
          }}
          canRequest
        />,
        render,
        app,
      ),
    ).toEqual([]);
  });

  test("the proponent open EOC has no violations", async ({ render, app }) => {
    expect(
      await check(
        <EOCInformationRequestSection
          designatedActionId={3}
          requirement={{
            id: "11",
            evidenceRequirementId: 11,
            requirementNumber: 1,
            title: "Commissioning report",
            description: "Commissioning report",
          }}
          index={0}
          request={openRequest}
          isSigner
          expanded
          setExpanded={() => undefined}
        />,
        render,
        app,
      ),
    ).toEqual([]);
  });

  test("the request files have no violations", async ({ render, app }) => {
    expect(
      await check(
        <EOCInformationRequestDocuments
          designatedActionId={3}
          request={openRequest}
          requirementNumber={1}
          editable
        />,
        render,
        app,
      ),
    ).toEqual([]);
  });

  test("the request history has no violations", async ({ render, app }) => {
    expect(
      await check(
        <EOCInformationRequestHistory
          designatedActionId={3}
          requests={[answeredRequest]}
          requirementId="11"
        />,
        render,
        app,
      ),
    ).toEqual([]);
  });
});
