import { useEffect, useRef } from "react";
import { DISCLAIMER, SITE_NAME } from "@/shared/disclaimer";

const STORAGE_KEY = "disclaimer-accepted";

// localStorage throws in some browsers when storage is blocked. The dialog then
// shows on every visit, and the site still works.
function wasAccepted(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) !== null;
  } catch {
    return false;
  }
}

function saveAccepted(): void {
  try {
    localStorage.setItem(STORAGE_KEY, "yes");
  } catch {
    // Nothing to do: see above.
  }
}

/** The banner on every page, and the dialog that covers the page on a first visit. */
export function Disclaimer() {
  const dialog = useRef<HTMLDialogElement>(null);

  function open() {
    // StrictMode runs effects twice, and showModal throws if the dialog is already open.
    if (!dialog.current?.open) {
      dialog.current?.showModal();
    }
  }

  function accept() {
    saveAccepted();
    dialog.current?.close();
  }

  useEffect(() => {
    if (!wasAccepted()) {
      open();
    }
  }, []);

  return (
    <>
      <aside className="disclaimer-banner" aria-label="Disclaimer">
        <strong>{SITE_NAME}</strong>
        <button type="button" onClick={open}>
          Read the disclaimer
        </button>
      </aside>

      {/* Escape must not skip it: closedby does that, and onCancel covers browsers without it. */}
      <dialog
        ref={dialog}
        className="disclaimer-dialog"
        closedby="none"
        aria-labelledby="disclaimer-title"
        onCancel={(event) => event.preventDefault()}
      >
        <h2 id="disclaimer-title">{SITE_NAME}</h2>
        <p>{DISCLAIMER}</p>
        <button type="button" onClick={accept}>
          I understand
        </button>
      </dialog>
    </>
  );
}
