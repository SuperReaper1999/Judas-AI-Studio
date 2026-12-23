import {world,physics,console,input,ui} from 'judas';
import {driveVehicle,chaseVehicle,wheelsOf} from './vehicle-driver.js';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));

export default class {
 constructor(){this.k=0;this.index=0;this.steer=0;this.slip=0;this.queue=[];this.stop='';this.rest=0;}
 start(){
  this.car=world.entity('100');
  this.w=wheelsOf(this.car);
  this.hud=ui.get('vehicle_workshop');this.hud.modal=false;
  this.route=[];
  for(let j=0;j<64;j++)this.route.push(world.entity(String(300+j)).transform.position);
  this.profile=world.entity('1000').transform.position;
  this.sensor=world.entity('999').transform.position;
 }
 presentationUpdate(){chaseVehicle(this.car);}
 fixedUpdate(){
  const k=this.k++,e=this.car;
  if(this.done)return;
  if(input.held('vehicle_brake'))this.stop='manual';
  if(k%3!==0)return;
  const p=e.transform.position,q=e.transform.rotation,v=e.velocity;
  const fx=-2*(q.x*q.z+q.w*q.y),fz=2*(q.x*q.x+q.y*q.y)-1;
  const speed=Math.hypot(v.x,v.z);
  const at=i=>this.route[i%64];
  const dist=t=>Math.hypot(t.x-p.x,t.z-p.z);
  const delta=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
  if(this.index<64&&dist(at(this.index+1))<dist(at(this.index)))this.index++;
  let aim=this.index,along=0;
  while(along<3+.33*speed && aim<this.index+12){
   along+=delta(at(aim),at(aim+1));aim++;
  }
  const target=at(aim),dx=target.x-p.x,dz=target.z-p.z;
  const heading=Math.atan2(fz*dx-fx*dz,fx*dx+fz*dz);
  const a=at(this.index),b=at(this.index+2),c=at(this.index+4);
  const curvature=2*Math.abs((b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x))/(delta(a,b)*delta(b,c)*delta(a,c));
  const live=this.w.filter(w=>w.wheel.state.contact);
  const slip=live.length?Math.max(...live.map(w=>Math.abs(w.wheel.state.slipRatio))):0;
  this.slip=.85*this.slip+.15*Math.min(1,slip);
  const range=physics.sphereCast({x:p.x+fx*1.6,y:.95,z:p.z+fz*1.6},.65,{x:fx,y:0,z:fz},20,{ignored:[e,...this.w]});
  const sensor=this.sensor;
  this.queue.push([k,range?range.distance:20]);
  const sample=this.queue[Math.max(0,this.queue.length-1-sensor.x)];
  if(this.queue.length>16)this.queue.shift();
  const reading=sensor.y===1&&k>=195?null:sample[1]+sensor.z*Math.sin(k*1.7);
  if(!this.stop){
   if(this.w.length!==4)this.stop='wheels';
   else if(world.entity('990').valid)this.stop='door';
   else if(!Number.isFinite(reading)||reading<0||k-sample[0]>12)this.stop='sensor';
   else if(reading<3+speed*.22+speed*speed/10)this.stop='blocked';
  }
  const adaptive=this.profile.x>0;
  const cap=this.profile.y;
  const accel=this.profile.z;
  const demand=adaptive?Math.min(cap,Math.sqrt(accel/(.001+curvature)))*clamp(1.12-.65*this.slip,.55,1):7;
  const req=clamp(1.9*2*Math.sin(heading)/Math.max(2,dist(target))*(1+.003*speed*speed)/.54,-1,1);
  this.steer+=clamp(req-this.steer,-.13,.13);
  if(this.index>=64)this.stop=this.stop||'finish';
  if(k<45){driveVehicle(e,0,0,500);return;}
  const gas=this.stop?0:clamp((demand-speed)*.48,0,1);
  const brake=this.stop?1:clamp((speed-demand-.3)*.45,0,1);
  driveVehicle(e,gas,this.steer,brake*520,.54);
  this.hud.get('telemetry').text='STUDIO   /   Circuit trial    '+this.index+' / 64    '+Math.round(speed*3.6)+' km/h    '+(this.stop||'Auto');
  if(world.entity('998').valid)console.log('sample '+JSON.stringify([k,p.x,p.z,speed,this.index,this.steer,gas,brake,reading,live.length,this.slip,this.stop,fx,fz]));
  if(this.stop && speed<.15)this.rest++;else this.rest=0;
  if(this.rest>=10){this.done=true;console.log('park '+this.stop);}
 }
}
