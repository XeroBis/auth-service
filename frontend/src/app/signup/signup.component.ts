import { HttpErrorResponse } from '@angular/common/http';
import { NgIf } from '@angular/common';
import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService } from '../auth.service';

@Component({
  selector: 'app-signup',
  standalone: true,
  imports: [FormsModule, RouterLink, NgIf, TranslatePipe],
  templateUrl: './signup.component.html',
  styleUrl: './signup.component.css'
})
export class SignupComponent {
  email = '';
  password = '';
  pseudo = '';
  registerSecret = '';
  error = '';

  constructor(
    private readonly auth: AuthService,
    private readonly router: Router
  ) {}

  async submit(): Promise<void> {
    this.error = '';
    try {
      await this.auth.register(
        { email: this.email, password: this.password, pseudo: this.pseudo || undefined },
        this.registerSecret
      );
      this.router.navigateByUrl('/' + window.location.search);
    } catch (err) {
      const status = err instanceof HttpErrorResponse ? err.status : 0;
      if (status === 403) {
        this.error = 'SIGNUP.ERROR_CODE';
      } else if (status === 409) {
        this.error = 'SIGNUP.ERROR_EMAIL_TAKEN';
      } else {
        this.error = 'SIGNUP.ERROR_GENERIC';
      }
    }
  }
}
