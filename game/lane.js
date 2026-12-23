import {entity, world, network} from 'judas';
const port = PORT;
const policy = POLICY;
function command(error, speed) {
    return Math.max(-1, Math.min(1, policy[0]*error - policy[1]*speed));
}
export default class {
    presentationUpdate() {
        world.setView({position:{x:0,y:0,z:20}, rotation:{w:1,x:0,y:0,z:0}},
                      60, {projection:'orthographic',height:4,near:.01,far:100});
    }
    destroy() { world.clearView(); }

    start() {
        this.state = {tick:0, held:0, u:0, id:policy[2]};
        if(port) {
            this.server=network.launch.mode==='host';
            if(this.server) network.host({address:'127.0.0.1',port:port,maxPeers:4,controls:['move_x']});
            else network.join({address:'127.0.0.1',port:port,name:'Lane observer'});
            return;
        }
        for(let i=0;i<32;i++) {
            const row=[];
            for(let j=0;j<32;j++) row.push(command((i-16)/8,(j-16)/8));
            console.log("VECTOR "+i+" "+JSON.stringify(row));
        }
    }
    restore() {
        if(this.state.id!==policy[2]) {
            this.state.id=policy[2];
            this.state.u=0;
            this.state.held=0;
        }
        console.log("RESUME "+JSON.stringify(this.state));
    }
    fixedUpdate(dt) {
        const body=entity("1");
        const s=this.state;
        if(port) {
            if(!this.server) {
                if(network.status!=='connected') return;
                network.sendInput({move_x:-1});
                const replica=network.entities.find(e=>e.entity.id==='1');
                if(!replica) return;
                if(!this.checked) {
                    try { replica.state={tick:-1}; }
                    catch(e) { console.log("WRITE rejected "+String(e)); }
                    this.checked=true;
                }
                if(replica.state.tick!==this.last) {
                    this.last=replica.state.tick;
                    console.log("OBS "+JSON.stringify([this.last,body.transform.position.x,replica.owner]));
                }
                return;
            }
            if(network.status!=='listening') return;
            if(!this.record) this.record=network.replicate(body,{owner:'host',state:{tick:0}});
            const count=network.peers.filter(p=>p.connected && p.id!=='host' && network.input(p.id).move_x===-1).length;
            if(count!==this.count) {
                console.log("INPUTS "+count);
                this.count=count;
            }
            if(!s.tick && count<2) return;
            this.record.state={tick:s.tick+1};
        }
        const x=body.transform.position.x;
        const error=entity("2").transform.position.x-x;
        const v=body.velocity.x;
        if(s.tick%Math.round(.05/dt)===0 || s.u===0) {
            s.u=command(error,v);
            console.log("LANE "+JSON.stringify([s.tick,x,v,error,s.u,dt,s.held,s.id]));
        }
        s.held=Math.abs(error)<=.1 && Math.abs(v)<=.1 ? s.held+1 : 0;
        s.tick++;
        body.velocity={x:v+4*s.u*dt,y:0,z:0};
    }
}
