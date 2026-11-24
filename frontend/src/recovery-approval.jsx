import React, { useId, useRef } from "react";
import { Check, ShieldCheck } from "lucide-react";

export function RecoveryApproval({ label, action, record, disabled, onConfirm }) {
  const dialog = useRef(null);
  const trigger = useRef(null);
  const titleId = useId();
  const descriptionId = useId();
  return (
    <>
      <button ref={trigger} type="button" className="primary" disabled={disabled}
        onClick={() => dialog.current.showModal()}>
        <Check size={16} aria-hidden="true" />{label}
      </button>
      <dialog className="approval-sheet" ref={dialog} aria-labelledby={titleId}
        aria-describedby={descriptionId} onClose={() => trigger.current?.focus()}>
        <div className="approval-emblem"><ShieldCheck size={24} aria-hidden="true" /></div>
        <h2 id={titleId}>Confirm recovery approval</h2>
        <p id={descriptionId}>Your approval will be recorded for this action in the simulated campus.</p>
        <dl><div><dt>Record</dt><dd>{record}</dd></div><div><dt>Action</dt><dd>{action}</dd></div></dl>
        <div className="action-group">
          <button type="button" className="secondary" autoFocus onClick={() => dialog.current.close()}>Cancel</button>
          <button type="button" className="primary" disabled={disabled} onClick={() => {
            dialog.current.close();
            onConfirm();
          }}>Confirm approval</button>
        </div>
      </dialog>
    </>
  );
}
