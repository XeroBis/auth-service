import { HttpErrorResponse } from '@angular/common/http';
import { NgIf } from '@angular/common';
import { Component, EventEmitter, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';

import { AuthService } from '../auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [FormsModule, RouterLink, NgIf, TranslatePipe],
  templateUrl: './login.component.html',
  styleUrl: './login.component.css'
})
export class LoginComponent {
  email = '';
  password = '';
  error = '';

  /** Emitted after a successful login that didn't leave the page via an explicit redirect. */
  @Output() success = new EventEmitter<void>();

  constructor(private readonly auth: AuthService, private readonly router: Router) {}

  async submit(): Promise<void> {
    this.error = '';
    try {
      await this.auth.login({ email: this.email, password: this.password });
      if (this.auth.hasExplicitRedirect()) {
        window.location.href = this.auth.safeRedirectTarget();
      } else {
        this.success.emit();
        this.router.navigateByUrl('/');
      }
    } catch (err) {
      const status = err instanceof HttpErrorResponse ? err.status : 0;
      this.error = status === 401 ? 'LOGIN.ERROR_INVALID' : 'LOGIN.ERROR_GENERIC';
    }
  }
}
