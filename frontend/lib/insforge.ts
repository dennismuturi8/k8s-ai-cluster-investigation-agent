/**
 * insforge.ts
 * -----------
 * Single shared InsForge client instance for the entire frontend.
 *
 * Import `insforge` wherever you need auth, database, or realtime.
 */
import { createClient } from '@insforge/sdk';

const BASE_URL = process.env.NEXT_PUBLIC_INSFORGE_URL!;
const ANON_KEY = process.env.NEXT_PUBLIC_INSFORGE_ANON_KEY!;

export const insforge = createClient({
  baseUrl: BASE_URL,
  anonKey: ANON_KEY,
});
