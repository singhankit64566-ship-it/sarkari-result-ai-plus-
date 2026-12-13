"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="wrap">
      <h1>Updates unavailable</h1>
      <p>
        We couldn’t reach the notice service. Check the official portal for
        urgent deadlines.
      </p>
      <button onClick={reset}>Try again</button>
    </main>
  );
}
