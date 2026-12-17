import { Component, OnInit, OnDestroy } from '@angular/core';
import { Subscription } from 'rxjs';
import { WebSocketService } from '../services/websocket.service';

@Component({
  selector: 'app-navbar',
  templateUrl: './navbar.component.html',
  styleUrls: ['./navbar.component.css']
})
export class NavbarComponent implements OnInit, OnDestroy {
  alarmIsOn: boolean = false;
  private alarmSubscription: Subscription | undefined;

  constructor(private webSocketService: WebSocketService) { }

  ngOnInit(): void {
    this.alarmSubscription = this.webSocketService.listen('alarm_command').subscribe((command: any) => {
      if (command.state === 'on') {
        this.alarmIsOn = true;
        console.log('Alarm uključen!');
      } else if (command.state === 'off') {
        this.alarmIsOn = false;
        console.log('Alarm isključen.');
      }
    });
  }

  ngOnDestroy(): void {
    if (this.alarmSubscription) {
      this.alarmSubscription.unsubscribe();
    }
  }

}