// lib/openai.ts
import "server-only";
import OpenAI from "openai";

export const openai = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY!, // UWAGA: bez NEXT_PUBLIC_
});

