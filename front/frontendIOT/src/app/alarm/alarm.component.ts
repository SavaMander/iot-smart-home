import { Component, OnInit, OnDestroy } from '@angular/core';
import { Subscription, timer } from 'rxjs';
import { WebSocketService } from '../services/websocket.service';
import { HttpClient } from '@angular/common/http';

interface PersonCountPayload {
  count: number;
}

interface ActuatorCommand {
  device: string;
  command: 'turn_on' | 'turn_off';
}

@Component({
  selector: 'app-home-status',
  templateUrl: './alarm.component.html',
  styleUrls: ['./alarm.component.css']
})
export class AlarmComponent implements OnInit, OnDestroy {

  public personCount: number = 0;
  public isLightOn: boolean = false;
  public pinCode: string = '';
  private lightOffTimerSubscription: Subscription | undefined;
  alarmTime: string = '';
  private subscriptions: Subscription = new Subscription();

  constructor(private webSocketService: WebSocketService, private http: HttpClient) { }

  ngOnInit(): void {
    const countSubscription = this.webSocketService
      .listen<PersonCountPayload>('person_count_updated')
      .subscribe(payload => {
        console.log(`Novi broj osoba primljen: ${payload.count}`);
        this.personCount = payload.count;
      });

    const commandSubscription = this.webSocketService
      .listen<ActuatorCommand>('actuate_command')
      .subscribe(command => {
        if (command.device === 'DL1' && command.command === 'turn_on') {
          this.handleLightOn();
        }
      });

    this.subscriptions.add(countSubscription);
    this.subscriptions.add(commandSubscription);
  }

   setAlarm(): void {
    if (this.alarmTime) {
      this.http.post('http://localhost:5000/set_alarm', { time: this.alarmTime, device: 'BB' })
        .subscribe(
          (response) => {console.log('Budilnik podešen:', response); alert("Bedroom Buzzer set for "+this.alarmTime);},
          (error) => console.error('Greška pri podešavanju budilnika:', error)
        );
    }
  }

  stopAlarm(): void {
    console.log('Slanje komande za gašenje budilnika...');
    this.http.post('http://localhost:5000/stop_bb_alarm', {}).subscribe({
      next: (response) => {
        console.log('Budilnik ugašen:', response);
        alert("Bedroom Buzzer is off"+this.alarmTime);
      },
      error: (error) => {
        console.error('Greška pri gašenju budilnika:', error);
      }
    });
  }

  private handleLightOn(): void {
    console.log('Komanda primljena: Uključi DL1 na 10 sekundi.');
    this.isLightOn = true;

    if (this.lightOffTimerSubscription) {
      this.lightOffTimerSubscription.unsubscribe();
    }

    this.lightOffTimerSubscription = timer(10000).subscribe(() => {
      console.log('Gasi se DL1 svetlo.');
      this.isLightOn = false;
    });
    this.subscriptions.add(this.lightOffTimerSubscription);
  }
  public turnOffAlarmWithPin(): void {
    console.log('Slanje PIN koda za gašenje alarma...');
    this.http.post('http://localhost:5000/alarm/control', { pin: this.pinCode }).subscribe({
      next: (response: any) => {
        alert(response.message);
        this.pinCode = ''; 
      },
      error: (error) => {
        console.error('Greška pri gašenju alarma:', error);
        alert('Failed to deactivate alarm, check PIN code.');
      }
    });
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }
}