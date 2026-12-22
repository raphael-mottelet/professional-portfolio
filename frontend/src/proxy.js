import { NextResponse } from 'next/server';

// Moteurs de recherche et aperçus de liens (LinkedIn, Discord...) : utiles, donc acceptés.
const WELCOME = /googlebot|bingbot|duckduckbot|qwant|applebot\/|ecosia|linkedinbot|twitterbot|facebookexternalhit|slackbot|discordbot|whatsapp|telegrambot/i;

// Même liste que le backend (visitors_app/network.py).
const ROBOTS = /curl|wget|python|aiohttp|httpx|scrapy|go-http-client|java\/|okhttp|libwww|perl|ruby|node-fetch|axios\/|undici|headless|phantomjs|selenium|playwright|puppeteer|httrack|crawler|spider|scraper|bot\b|bot\/|ccbot|anthropic|claude-web|bytespider|perplexity|meta-externalagent|diffbot|omgili|cohere-ai|ahrefs|semrush|mj12|petalbot|dataforseo/i;

export function proxy(request) {
  const userAgent = request.headers.get('user-agent') ?? '';
  if (!userAgent || (ROBOTS.test(userAgent) && !WELCOME.test(userAgent))) {
    return new NextResponse('Accès refusé.', { status: 403 });
  }
  return NextResponse.next();
}

// robots.txt reste lisible par tous : c'est là que les robots apprennent les règles.
export const config = { matcher: '/((?!robots.txt).*)' };
