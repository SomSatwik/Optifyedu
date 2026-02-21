export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="glass rounded-2xl p-8 max-w-2xl">
        <h1 className="text-4xl font-bold mb-4">SyllabusGuard</h1>
        <p className="text-lg mb-6">
          Hallucination-resistant academic AI system with syllabus-grounded
          question answering.
        </p>
        <div className="flex gap-4">
          <a
            href="/student/dashboard"
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
          >
            Student Dashboard
          </a>
          <a
            href="/faculty/upload"
            className="px-6 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition"
          >
            Faculty Portal
          </a>
        </div>
      </div>
    </main>
  );
}
