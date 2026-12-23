import {entity,world,physics} from 'judas';
const cases=CASES;
const bindings=BINDINGS;
const actuator=ACTUATOR;
function control(w,a,b) {
    return Math.tanh(w[0]*a+w[1]*b);
}
export default class {
    start() {
        this.state={tick:0};
        this.restore();
    }
    restore() {
        this.joints=[];
        for(let i=0;i<cases.length;i++) this.joints.push(physics.joint(entity(String(2*i+2))));
    }
    presentationUpdate() {
        world.setView({position:{x:1.5,y:.25,z:20},rotation:{w:1,x:0,y:0,z:0}},
            60,{projection:'orthographic',height:4,near:.01,far:100});
    }
    fixedUpdate(dt) {
        const frame=this.state.tick++;
        for(let i=0;i<cases.length;i++) {
            const body=entity(String(2*i+1));
            const pose=body.transform;
            const q=pose.rotation;
            const angle=Math.atan2(2*q.w*q.z,1-2*q.z*q.z);
            const rate=body.angularVelocity.z;
            const sensors=[angle,rate,Math.sin(angle),pose.position.x-3*i];
            const a=sensors[bindings[0][0]]*bindings[0][1];
            const b=sensors[bindings[1][0]]*bindings[1][1];
            const cfg=cases[i];
            const raw=cfg[1]*angle+cfg[2]*rate;
            const u=cfg[3]===0 ? Math.max(-1,Math.min(1,raw)) : control([cfg[1],cfg[2]],a,b);
            const torque=Number.isFinite(u)?u*actuator[1]:0;
            const kick=frame%180<12 ? cfg[0]*(Math.floor(frame/180)%2===0?1:-1) : 0;
            body.applyForce({x:0,y:-9.81,z:0});
            body.applyTorque({x:0,y:0,z:torque+kick});
            if(frame<180) {
                const dx=pose.position.x-3*i+.5*Math.sin(angle);
                const dy=pose.position.y-.5*Math.cos(angle);
                console.log('ROD '+JSON.stringify([i,frame,a,b,u,angle,rate,Math.sqrt(dx*dx+dy*dy),this.joints[i].state.type]));
            }
        }
    }
}
