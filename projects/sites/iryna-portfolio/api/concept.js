// Vercel Function: POST /api/concept → міні-концепція від Claude.
// Ключ ANTHROPIC_API_KEY задається у Vercel → Project → Settings → Environment Variables. У коді й браузері його немає.
import { createHandler } from "./_concept.js";

export const POST = createHandler();
export const maxDuration = 60;
