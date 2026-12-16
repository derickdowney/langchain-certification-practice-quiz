import { useQuery } from "@tanstack/react-query";
import { apiGetIfChanged } from "@/shared/api";
import { BANK_FORMAT, type QuestionBank } from "@/shared/question_bank/bank";
import {
  readStoredBank,
  saveBank,
  type StoredBank,
} from "@/shared/question_bank/store";

export type QuestionBankState =
  | { status: "loading" }
  | { status: "error"; retry: () => void }
  | { status: "ready"; bank: QuestionBank };

// One check per page load, however many screens use the hook.
const ONCE = { staleTime: Infinity, gcTime: Infinity };

async function loadLatestBank(
  stored: StoredBank | null,
): Promise<QuestionBank> {
  const latest = await apiGetIfChanged<QuestionBank>(
    "/question-bank",
    stored?.etag ?? null,
  );
  if (latest === null) {
    if (stored === null) {
      throw new Error("The server answered 304, but there is no stored bank");
    }
    return stored.bank;
  }
  if (latest.data.format !== BANK_FORMAT) {
    throw new Error(`Can't read question bank format ${latest.data.format}`);
  }
  await saveBank({ bank: latest.data, etag: latest.etag });
  return latest.data;
}

/**
 * The question bank: the browser's own copy right away if there is one, then a newer one once the
 * server has sent it. `error` means there is no bank at all. A failed check for a newer bank is
 * not an error.
 */
export function useQuestionBank(): QuestionBankState {
  const stored = useQuery({
    queryKey: ["question-bank", "stored"],
    queryFn: readStoredBank,
    // Reading IndexedDB needs no network, so don't pause it while offline.
    networkMode: "always",
    ...ONCE,
  });
  const latest = useQuery({
    queryKey: ["question-bank", "latest"],
    queryFn: () => loadLatestBank(stored.data ?? null),
    enabled: stored.isSuccess,
    ...ONCE,
  });

  const bank = latest.data ?? stored.data?.bank;
  if (bank) {
    return { status: "ready", bank };
  }
  if (latest.isError) {
    return { status: "error", retry: () => void latest.refetch() };
  }
  return { status: "loading" };
}
