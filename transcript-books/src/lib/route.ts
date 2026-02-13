export async function POST(req: Request) {
  // obsługa czatu
  return new Response(JSON.stringify({ message: "Chat API works!" }), { status: 200 });
}