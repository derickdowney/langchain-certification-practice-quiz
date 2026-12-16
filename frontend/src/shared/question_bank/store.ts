/** The browser's copy of the question bank, in IndexedDB. */
import { openDB, type DBSchema, type IDBPDatabase } from "idb";
import { BANK_FORMAT, type QuestionBank } from "@/shared/question_bank/bank";

export interface StoredBank {
  bank: QuestionBank;
  /** Exactly as the server sent it, because a proxy may have added `W/`. */
  etag: string | null;
}

interface QuizDatabase extends DBSchema {
  bank: { key: "current"; value: StoredBank };
}

/**
 * Open the database for one action, then close it. A connection left open in one tab would stop
 * another tab from upgrading the database.
 */
async function withDatabase<T>(
  action: (database: IDBPDatabase<QuizDatabase>) => Promise<T>,
): Promise<T> {
  const database = await openDB<QuizDatabase>("langchain-quiz", 1, {
    upgrade: (db) => {
      db.createObjectStore("bank");
    },
  });
  try {
    return await action(database);
  } finally {
    database.close();
  }
}

/** Gives `null` when there is no copy this code can read, or when IndexedDB doesn't work. */
export async function readStoredBank(): Promise<StoredBank | null> {
  try {
    const stored = await withDatabase((db) => db.get("bank", "current"));
    return stored?.bank.format === BANK_FORMAT ? stored : null;
  } catch {
    return null;
  }
}

export async function saveBank(stored: StoredBank): Promise<void> {
  try {
    await withDatabase((db) => db.put("bank", stored, "current"));
  } catch {
    // The app works without a copy. The next visit downloads the bank again.
  }
}
