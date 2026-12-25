export default function HomePage() {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || "not configured";
  return (
    <main>
      <h1>Twiggy Genie</h1>
      <p>Stage 0 deployment test is live.</p>
      <p>Backend API URL: {apiUrl}</p>
    </main>
  );
}
