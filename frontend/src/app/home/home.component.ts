import { HttpErrorResponse } from '@angular/common/http';
import { NgFor, NgIf } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService, UserInfo } from '../auth.service';
import { LoginComponent } from '../login/login.component';

interface AppLink {
  name: string;
  descriptionKey: string;
  url: string;
}

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [NgFor, NgIf, FormsModule, LoginComponent, TranslatePipe],
  templateUrl: './home.component.html',
  styleUrl: './home.component.css'
})
export class HomeComponent implements OnInit {
  readonly apps: AppLink[] = [
    {
      name: 'Pokemon Cards',
      descriptionKey: 'APPS.CARDS_DESC',
      url: 'https://cards.alanbignon.com/'
    },
    {
      name: 'Workout',
      descriptionKey: 'APPS.WORKOUT_DESC',
      url: 'https://alanbignon.com/'
    },
    {
      name: 'Media',
      descriptionKey: 'APPS.MEDIA_DESC',
      url: 'https://media.alanbignon.com/'
    }
  ];

  loading = true;
  user: UserInfo | null = null;
  pseudo = '';
  editingPseudo = false;
  pseudoError = '';
  pseudoSaving = false;
  languageSaving = false;
  languageError = '';

  constructor(private readonly auth: AuthService) {}

  async ngOnInit(): Promise<void> {
    await this.refreshUser();
    this.loading = false;
  }

  async onLoginSuccess(): Promise<void> {
    await this.refreshUser();
  }

  private async refreshUser(): Promise<void> {
    try {
      this.user = await this.auth.me();
      this.pseudo = this.user.pseudo ?? '';
    } catch {
      this.user = null;
    }
  }

  get displayName(): string {
    return this.user?.pseudo || this.user?.email || '';
  }

  startEditingPseudo(): void {
    this.pseudoError = '';
    this.pseudo = this.user?.pseudo ?? '';
    this.editingPseudo = true;
  }

  cancelEditingPseudo(): void {
    this.editingPseudo = false;
    this.pseudoError = '';
  }

  async savePseudo(): Promise<void> {
    this.pseudoError = '';
    this.pseudoSaving = true;
    try {
      this.user = await this.auth.updatePseudo(this.pseudo);
      this.editingPseudo = false;
    } catch (err) {
      const status = err instanceof HttpErrorResponse ? err.status : 0;
      this.pseudoError = status === 401 ? 'HOME.ERROR_SESSION_EXPIRED' : 'HOME.ERROR_PSEUDO_SAVE';
    } finally {
      this.pseudoSaving = false;
    }
  }

  get language(): string {
    return this.user?.language || 'fr';
  }

  async setLanguage(language: string): Promise<void> {
    if (language === this.language) return;
    this.languageError = '';
    this.languageSaving = true;
    try {
      this.user = await this.auth.updateLanguage(language);
    } catch (err) {
      const status = err instanceof HttpErrorResponse ? err.status : 0;
      this.languageError = status === 401 ? 'HOME.ERROR_SESSION_EXPIRED' : 'HOME.ERROR_LANGUAGE_SAVE';
    } finally {
      this.languageSaving = false;
    }
  }

  async logout(): Promise<void> {
    try {
      await this.auth.logout();
    } finally {
      this.user = null;
    }
  }
}
