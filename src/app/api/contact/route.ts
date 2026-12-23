import { NextResponse } from 'next/server';
import * as nodemailer from 'nodemailer';

// Same limits as the form. Anyone can call this route directly, so the browser's checks don't count.
const LENGTHS = { name: [3, 100], email: [7, 100], message: [5, 300] } as const;
const EMAIL = /^[^\s@<>()[\],;:"\\]+@[^\s@<>()[\],;:"\\]+\.[^\s@<>()[\],;:"\\]+$/;

// Kept in memory, so each server instance counts separately. This slows down floods, it doesn't fully stop them.
const WINDOW_MS = 10 * 60 * 1000;
const MAX_PER_VISITOR = 3;
const MAX_TOTAL = 20;
let recent: { ip: string; time: number }[] = [];

const reply = (status: number, message: string) => NextResponse.json({ status, message }, { status });

const isRateLimited = (ip: string) => {
  const now = Date.now();
  recent = recent.filter(r => now - r.time < WINDOW_MS);
  if (recent.length >= MAX_TOTAL || recent.filter(r => r.ip === ip).length >= MAX_PER_VISITOR) return true;
  recent.push({ ip, time: now });
  return false;
};

/** The trimmed fields, or null if anything is missing, too short, too long or not plain text. */
const parseFields = (body: unknown) => {
  if (typeof body !== 'object' || body === null) return null;
  const fields = { name: '', email: '', message: '' };
  for (const key of ['name', 'email', 'message'] as const) {
    const value = (body as Record<string, unknown>)[key];
    if (typeof value !== 'string') return null;
    fields[key] = value.trim();
    const [min, max] = LENGTHS[key];
    if (fields[key].length < min || fields[key].length > max) return null;
  }
  return EMAIL.test(fields.email) ? fields : null;
};

export async function POST(req: Request) {
  const body = await req.json().catch(() => null);
  const fields = parseFields(body);
  if (!fields) return reply(400, 'Please check your details and try again');

  // Hidden field that people never see. Bots that fill it in are told it worked, and nothing is sent.
  if (body.topic) return reply(200, 'Email sent successfully');

  const ip = req.headers.get('x-forwarded-for')?.split(',')[0].trim() || 'unknown';
  if (isRateLimited(ip)) return reply(429, 'Too many messages. Please try again later');

  const { name, email, message } = fields;
  const transporter = nodemailer.createTransport({
    service: 'Gmail',
    host: 'smtp.gmail.com',
    port: 465,
    secure: true,
    auth: {
      user: process.env.EMAIL,
      pass: process.env.EMAIL_PASSWORD,
    },
  });

  try {
    await transporter.sendMail({
      from: process.env.EMAIL,
      replyTo: { name, address: email },
      to: process.env.EMAIL,
      subject: `Message from ${name.replace(/\s+/g, ' ')}`,
      text: `${message}\n\n${name} <${email}>`,
      disableFileAccess: true,
      disableUrlAccess: true,
    });
    return reply(200, 'Email sent successfully');
  } catch (err) {
    console.error('Contact email failed to send', err);
    return reply(502, 'Email failed to send');
  }
}
