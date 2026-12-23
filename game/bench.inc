start() {
        this.state={tick:0, commands:[]};
        for(let i=0;i<COUNT;i++) this.state.commands.push(0);
    }
    fixedUpdate(dt) {
        const s=this.state;
        const decide=s.tick%3===0;
        const target=entity("2").transform.position.x*(Math.floor(s.tick/180)%2===0?1:-1);
        for(let i=0;i<COUNT;i++) {
            const body=entity(String(i===0?1:10+i));
            const v=body.velocity.x;
            if(decide) {
                const error=target-body.transform.position.x;
                s.commands[i]=DISABLED?0:command(error,v);
            }
            body.velocity={x:v+4*s.commands[i]*dt,y:0,z:0};
        }
        s.tick++;
    }
}
