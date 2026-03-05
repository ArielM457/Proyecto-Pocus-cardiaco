import { Component, ViewEncapsulation } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Layout } from './shared/ui/layout/layout';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, Layout],
  encapsulation: ViewEncapsulation.None,
  template: `
    <app-layout>
      <router-outlet />
    </app-layout>
  `
})
export class App {}
