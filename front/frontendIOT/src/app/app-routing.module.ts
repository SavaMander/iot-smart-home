import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { Pi1Component } from './pi1/pi1.component';
import { Pi2Component } from './pi2/pi2.component';
import { Pi3Component } from './pi3/pi3.component';
import { AlarmComponent } from './alarm/alarm.component';

const routes: Routes = [
  {component: Pi1Component, path: "pi1"},
  {component: Pi2Component, path: "pi2"},
  {component: Pi3Component, path: "pi3"},
  {component: AlarmComponent, path: "status"}
];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule]
})
export class AppRoutingModule { }
