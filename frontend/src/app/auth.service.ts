import { HttpClient } from '@angular/common/http';
import { Injectable, Signal, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

const ALLOWED_HOST_SUFFIX = '.alanbignon.com';
const DEFAULT_REDIRECT = 'https://alanbignon.com/';

export interface Credentials {
  email: string;
  password: string;
}

export interface SignupDetails extends Credentials {
  pseudo?: string;
}

export interface UserInfo {
  id: number;
  email: string;
  pseudo: string | null;
  language: string | null;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly LANGUAGE_KEY = 'auth_language';

  private readonly _language = signal<string | null>(localStorage.getItem(this.LANGUAGE_KEY));
  /** Best-known language preference, persisted across reloads so the UI can pick a
   * language before the session is confirmed with the backend. */
  readonly language: Signal<string | null> = this._language.asReadonly();

  constructor(private readonly http: HttpClient) {}

  private rememberLanguage(user: UserInfo): UserInfo {
    this._language.set(user.language);
    if (user.language) {
      localStorage.setItem(this.LANGUAGE_KEY, user.language);
    } else {
      localStorage.removeItem(this.LANGUAGE_KEY);
    }
    return user;
  }

  login(credentials: Credentials): Promise<unknown> {
    return firstValueFrom(
      this.http.post('/api/auth/login', credentials, { withCredentials: true })
    );
  }

  register(details: SignupDetails, registerSecret: string): Promise<unknown> {
    return firstValueFrom(
      this.http.post('/api/auth/register', details, {
        withCredentials: true,
        headers: { 'X-Register-Secret': registerSecret }
      })
    );
  }

  me(): Promise<UserInfo> {
    return firstValueFrom(
      this.http.get<UserInfo>('/api/auth/me', { withCredentials: true })
    ).then((user) => this.rememberLanguage(user));
  }

  updatePseudo(pseudo: string): Promise<UserInfo> {
    const csrfToken = this.readCookie('csrf_token');
    return firstValueFrom(
      this.http.patch<UserInfo>(
        '/api/auth/me',
        { pseudo },
        {
          withCredentials: true,
          headers: csrfToken ? { 'x-csrf-token': csrfToken } : {}
        }
      )
    );
  }

  updateLanguage(language: string): Promise<UserInfo> {
    const csrfToken = this.readCookie('csrf_token');
    return firstValueFrom(
      this.http.patch<UserInfo>(
        '/api/auth/me/language',
        { language },
        {
          withCredentials: true,
          headers: csrfToken ? { 'x-csrf-token': csrfToken } : {}
        }
      )
    ).then((user) => this.rememberLanguage(user));
  }

  logout(): Promise<unknown> {
    const csrfToken = this.readCookie('csrf_token');
    return firstValueFrom(
      this.http.post('/api/auth/logout', null, {
        withCredentials: true,
        headers: csrfToken ? { 'x-csrf-token': csrfToken } : {}
      })
    );
  }

  private readCookie(name: string): string | null {
    const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
    return match ? decodeURIComponent(match[1]) : null;
  }

  hasExplicitRedirect(): boolean {
    return this.validRedirectUrl() !== null;
  }

  safeRedirectTarget(): string {
    return this.validRedirectUrl()?.toString() ?? DEFAULT_REDIRECT;
  }

  private validRedirectUrl(): URL | null {
    const raw = new URLSearchParams(window.location.search).get('redirect');
    if (!raw) return null;
    try {
      const url = new URL(raw);
      const host = url.hostname;
      if (
        url.protocol === 'https:' &&
        (host === 'alanbignon.com' || host.endsWith(ALLOWED_HOST_SUFFIX))
      ) {
        return url;
      }
    } catch {
      // fall through to null below
    }
    return null;
  }
}
