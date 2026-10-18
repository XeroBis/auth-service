import { Component, effect } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { TranslateService } from '@ngx-translate/core';

import { AuthService } from './auth.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent {
  title = 'auth-frontend';

  constructor(auth: AuthService, translate: TranslateService) {
    effect(() => translate.use(auth.language() ?? 'fr'));
  }
}
