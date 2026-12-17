import { Injectable } from '@angular/core';
import { Socket } from 'ngx-socket-io';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class WebSocketService {

  constructor(private socket: Socket) { }

  public listen<T>(eventName: string): Observable<T> {
    return this.socket.fromEvent<T>(eventName);
  }

  public emit(eventName: string, data: any): void {
    this.socket.emit(eventName, data);
  }

  public onConnect(): Observable<any> {
    return this.socket.fromEvent('connect');
  }

  public onDisconnect(): Observable<any> {
    return this.socket.fromEvent('disconnect');
  }
}