import { ApplicationConfig, provideZoneChangeDetection } from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideHttpClient, withFetch } from '@angular/common/http';
import { TranslateLoader, TranslationObject, provideTranslateService } from '@ngx-translate/core';
import { Observable, of } from 'rxjs';

import { routes } from './app.routes';
import en from '../assets/i18n/en.json';
import fr from '../assets/i18n/fr.json';

const TRANSLATIONS: Record<string, object> = { en, fr };

class StaticLoader implements TranslateLoader {
  getTranslation(lang: string): Observable<TranslationObject> {
    return of((TRANSLATIONS[lang] ?? TRANSLATIONS['fr']) as TranslationObject);
  }
}

export const appConfig: ApplicationConfig = {
  providers: [
    provideZoneChangeDetection({ eventCoalescing: true }),
    provideRouter(routes),
    provideHttpClient(withFetch()),
    provideTranslateService({
      fallbackLang: 'fr',
      loader: { provide: TranslateLoader, useClass: StaticLoader },
    }),
  ]
};
