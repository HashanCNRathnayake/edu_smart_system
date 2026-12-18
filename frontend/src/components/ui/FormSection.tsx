import type { ReactNode } from 'react';

/** Groups related fields without changing their validation or submission behavior. */
export default function FormSection({title, children}: {title:string; children:ReactNode}) {
  return <section className="record-section"><h4>{title}</h4><div className="record-grid">{children}</div></section>;
}
