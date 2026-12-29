// The speaker: a raymarched (signed distance field) character drawn in one fragment shader, returned as a transparent canvas.
// Everything comes from the arguments, so the same frame always gives the same picture.
'use strict';
const VS = `#version 300 es
void main(){ vec2 p = vec2((gl_VertexID<<1)&2, gl_VertexID&2); gl_Position = vec4(p*2.0-1.0, 0, 1); }`;

const FS = `#version 300 es
precision highp float;
out vec4 frag;
uniform vec2 uRes, uHead; uniform float uS, uSS, uYaw;
uniform vec3 uRot;                 // head yaw, pitch, roll
uniform vec4 uMouth;               // half width, open, smile, round
uniform vec4 uEyes;                // upper lid, lower lid, gaze x, gaze y
uniform vec4 uBrow;                // left inner, left outer, right inner, right outer
uniform vec3 uKeyDir, uKey, uFill, uRim, uAmb;
uniform vec3 uSkin, uHair, uKnit, uShirt, uLip, uIris, uFrame;
uniform vec3 uEl[2], uWr[2], uHu[2], uHn[2]; uniform float uCurl[2], uPoint[2];
uniform float uGlasses, uBlush;
uniform vec3 uNeon;
uniform int uZ;                    // always 0: loop bounds the compiler cannot unroll (a d3d11 compile would take minutes)

mat3 rotX(float a){float c=cos(a),s=sin(a);return mat3(1,0,0, 0,c,s, 0,-s,c);}
mat3 rotY(float a){float c=cos(a),s=sin(a);return mat3(c,0,-s, 0,1,0, s,0,c);}
mat3 rotZ(float a){float c=cos(a),s=sin(a);return mat3(c,s,0, -s,c,0, 0,0,1);}
mat3 H;                             // world -> head
const vec3 NECK = vec3(0.0,-0.95,-0.05);

float smin(float a,float b,float k){float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0);return mix(b,a,h)-k*h*(1.0-h);}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
float sph(vec3 p,float r){return length(p)-r;}
float ell(vec3 p,vec3 r){float k0=length(p/r),k1=length(p/(r*r));return k0*(k0-1.0)/k1;}
float cone(vec3 p,vec3 a,vec3 b,float ra,float rb){vec3 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.0,1.0);return length(pa-ba*h)-mix(ra,rb,h);}
float torusZ(vec3 p,float R,float r){vec2 q=vec2(length(p.xy)-R,p.z);return length(q)-r;}
float torusY(vec3 p,float R,float r){vec2 q=vec2(length(p.xz)-R,p.y);return length(q)-r;}
float rbox(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0)-r;}

vec2 U(vec2 a,vec2 b){return a.x<b.x?a:b;}
// ids: 1 skin 2 eye 3 hair 4 lip 5 teeth 6 inner mouth 7 brow 8 frame 9 knit 10 shirt 11 lid 12 tongue 13 button 14 nail

const float EX=0.355, EY=0.03, EZ=0.63, ER=0.235;
const float MY=-0.55, MZ=0.775;

float cavity(vec3 p){
  float w=uMouth.x, o=uMouth.y;
  vec3 q=p-vec3(0,MY,MZ+0.02);
  float u=clamp(q.x/w,-1.2,1.2);
  q.y-=uMouth.z*0.095*(u*u-0.35);
  return max(ell(q,vec3(w,0.004+o*0.19,0.24)),abs(p.x)-w*1.03);   // never a seam past the corners of the lips
}

float lipTube(vec3 p,float side,float r){
  float w=uMouth.x, o=uMouth.y;
  float x=clamp(p.x,-w,w), u=x/w, k=max(0.0,1.0-u*u);
  float y=MY+uMouth.z*0.095*(u*u-0.35)+side*(0.004+o*0.19)*pow(k,0.6);
  if(side>0.0) y+=0.012*k - 0.014*exp(-u*u*30.0);
  float z=MZ+0.050-0.62*x*x-(side<0.0?0.012:0.0);
  return length(p-vec3(x,y,z))-r*(0.42+0.58*k);
}

vec2 face(vec3 p){
  vec3 ap=vec3(abs(p.x),p.y,p.z);
  float d=ell(p-vec3(0,0.12,-0.05),vec3(0.90,0.98,0.93));
  d=smin(d,ell(p-vec3(0,-0.34,0.10),vec3(0.71,0.70,0.70)),0.25);
  d=smin(d,sph(ap-vec3(0.42,-0.30,0.48),0.28),0.22);        // cheeks
  d=smin(d,sph(p-vec3(0,-0.82,0.52),0.17),0.24);            // chin
  d=smin(d,cone(p,vec3(0,0.00,0.80),vec3(0,-0.23,0.955),0.050,0.088),0.11);
  d=smin(d,sph(ap-vec3(0.075,-0.255,0.875),0.052),0.07);    // nostrils
  d=smin(d,ell(rotZ(0.0)*(ap-vec3(0.91,-0.06,-0.08)),vec3(0.11,0.23,0.15)),0.06);
  d=smax(d,-sph(ap-vec3(EX,EY,0.89),0.248),0.15);           // sockets
  d=smax(d,-cavity(p),0.035);
  float skinId = (cavity(p)<0.03 && p.z>0.3) ? 6.0 : 1.0;
  vec2 m=vec2(d,skinId);
  m.x=smin(m.x,cone(p,vec3(0,-0.7,-0.08),vec3(0,-1.6,-0.12),0.38,0.42),0.14);   // neck

  // eyes and lids
  vec3 q=ap-vec3(EX,EY,EZ);
  float shell=abs(length(q)-(ER+0.022))-0.022;
  float tu=uEyes.x, tl=uEyes.y;
  float up=max(shell,-(q.y*cos(tu)-q.z*sin(tu)));
  float lo=max(shell,q.y*cos(tl)-q.z*sin(tl));
  m.x=smin(m.x,lo-0.004,0.035);                              // the lower lid grows out of the cheek: no loose ledge
  m=U(m,vec2(length(q)-ER,2.0));
  m=U(m,vec2(up,11.0));

  // mouth
  float lips=min(lipTube(p,1.0,0.031),lipTube(p,-1.0,0.047));
  m=U(m,vec2(lips,4.0));
  if(uMouth.y>0.08){
    float o=uMouth.y;
    float teeth=max(rbox(p-vec3(0,MY+0.19*o*0.95+uMouth.z*0.03,MZ-0.085),vec3(uMouth.x*0.78,0.065*min(1.0,o*2.0),0.05),0.03), cavity(p)-0.015);
    m=U(m,vec2(teeth,5.0));
    float tongue=ell(p-vec3(0,MY-0.19*o*0.95,MZ-0.14),vec3(uMouth.x*0.6,0.06+0.03*o,0.14));
    m=U(m,vec2(max(tongue,cavity(p)-0.015),12.0));
  }

  // brows
  float side=p.x<0.0?0.0:1.0;
  float bi=side<0.5?uBrow.x:uBrow.z, bo=side<0.5?uBrow.y:uBrow.w;
  vec3 a=vec3(0.15,0.345+bi,0.915), b=vec3(0.38,0.425+(bi+bo)*0.5,0.885), c=vec3(0.61,0.345+bo,0.76);
  float br=min(cone(ap,a,b,0.043,0.040),cone(ap,b,c,0.040,0.016));
  m=U(m,vec2(br,7.0));

  if(uGlasses>0.5){
    float g=torusZ(ap-vec3(0.375,0.005,1.005-0.0),0.285,0.017);
    g=min(g,cone(ap,vec3(0.0,0.09,1.045),vec3(0.095,0.075,1.02),0.016,0.016));
    g=min(g,cone(ap,vec3(0.65,0.06,0.99),vec3(0.93,0.05,0.55),0.015,0.015));
    g=min(g,cone(ap,vec3(0.93,0.05,0.55),vec3(0.98,0.02,-0.05),0.015,0.015));
    m=U(m,vec2(g,8.0));
  }
  return m;
}

float hairSDF(vec3 p){
  // short, full, curly hair: a soft cloud with a side parting, broken into round curls
  float d=ell(p-vec3(0,0.26,-0.16),vec3(1.13,1.06,1.08));
  d=smin(d,ell(vec3(abs(p.x),p.yz)-vec3(0.80,-0.10,-0.18),vec3(0.40,0.52,0.60)),0.20);
  d=smax(d,-ell(p-vec3(0.05,-0.36,0.90),vec3(0.80,1.04,0.80)),0.08);
  d=smin(d,ell(rotZ(-0.42)*(p-vec3(-0.34,0.72,0.60)),vec3(0.56,0.22,0.32)),0.10);
  if(d<0.16){
    vec3 q=p*9.0+vec3(sin(p.y*4.0),sin(p.z*4.0+1.0),sin(p.x*4.0+2.0))*1.1;
    float c=sin(q.x)*sin(q.y)+sin(q.y)*sin(q.z)+sin(q.z)*sin(q.x);
    d-=0.052*c+0.012*sin(q.x*3.1)*sin(q.y*3.1)*sin(q.z*3.1);
  }
  return d*0.72;
}

vec2 handSDF(vec3 p,int i){
  vec3 W=uWr[i], u=normalize(uHu[i]), n=normalize(uHn[i]-u*dot(uHn[i],u)), s=cross(u,n);
  vec3 q=vec3(dot(p-W,s),dot(p-W,u),dot(p-W,n));
  if(length(q-vec3(0,0.3,0))>0.85) return vec2(length(q-vec3(0,0.3,0))-0.75,1.0);
  float d=rbox(q-vec3(0,0.20,0),vec3(0.20,0.21,0.085),0.082);
  d=smin(d,cone(q,vec3(0,-0.05,0),vec3(0,0.16,0),0.14,0.15),0.08);
  float curl=uCurl[i];
  for(int k=uZ;k<4;k++){
    float fk=float(k)-1.5;
    float c=curl; if(uPoint[i]>0.5 && k==(uPoint[i]>1.5?0:3)) c=0.0;
    float len=0.155-0.012*abs(fk)-(k==3?0.02:0.0);
    vec3 a=vec3(fk*0.099,0.37,0);
    vec3 b=a+vec3(fk*0.012*(1.0-c),cos(c*1.5)*len,sin(c*1.5)*len);
    vec3 e=b+vec3(fk*0.008*(1.0-c),cos(c*2.9)*len*0.9,sin(c*2.9)*len*0.9);
    float f=min(cone(q,a,b,0.052,0.047),cone(q,b,e,0.047,0.040));
    d=smin(d,f,0.025);
  }
  float side=(i==0)?1.0:-1.0;
  vec3 ta=vec3(side*0.15,0.10,0.02), tb=vec3(side*0.29,0.27,0.07-curl*-0.05), tc=vec3(side*(0.31-0.12*curl),0.42-0.08*curl,0.09+0.12*curl);
  d=smin(d,min(cone(q,ta,tb,0.085,0.058),cone(q,tb,tc,0.058,0.043)),0.05);
  return vec2(d,1.0);
}

vec2 body(vec3 p){
  vec3 ap=vec3(abs(p.x),p.y,p.z);
  float d=ell(p-vec3(0,-2.75,-0.20),vec3(1.22,1.28,0.76));
  d=smin(d,cone(ap,vec3(0.18,-1.80,-0.20),vec3(0.98,-2.20,-0.20),0.34,0.36),0.30);
  d=smin(d,cone(p,vec3(0,-2.9,-0.2),vec3(0,-9.0,-0.2),0.98,1.20),0.35);
  float top=p.y+1.40+0.0; d=smax(d,top,0.20);
  vec2 m=vec2(d,9.0);
  for(int i=uZ;i<2;i++){
    float side=i==0?-1.0:1.0;
    vec3 S=vec3(side*1.06,-2.20,-0.20);
    float a=cone(p,S,uEl[i],0.34,0.27);
    a=smin(a,cone(p,uEl[i],uWr[i],0.27,0.175),0.06);
    a=min(a,cone(p,uWr[i]-normalize(uWr[i]-uEl[i])*0.20,uWr[i]-normalize(uWr[i]-uEl[i])*0.01,0.205,0.195));
    m.x=smin(m.x,a,0.05);
  }
  float col=torusY(rotX(-0.24)*(p-vec3(0,-1.66,-0.10)),0.55,0.055);  // crew neck
  m=U(m,vec2(col,9.0));
  for(int i=uZ;i<2;i++) m=U(m,handSDF(p,i));
  return m;
}

vec2 map(vec3 p){
  vec3 hp=H*(p-NECK)+NECK;
  vec2 m=vec2(1e5,0);
  float hb=length(hp-vec3(0,-0.2,0))-1.85;
  if(hb<0.15){ m=face(hp); float h=hairSDF(hp); m=U(m,vec2(h,3.0)); }
  else m=vec2(hb,0.0);
  return U(m,body(p-vec3(0,0.14,0)));
}

vec3 normal(vec3 p,float e){
  vec3 n=vec3(0);
  for(int i=uZ;i<4;i++){ vec3 k=0.5773*(2.0*vec3(float(((i+3)>>1)&1),float((i>>1)&1),float(i&1))-1.0); n+=k*map(p+k*e).x; }
  return normalize(n);
}
float softShadow(vec3 ro,vec3 rd){
  float res=1.0,t=0.03+0.05*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(0.06711056,0.00583715))));  // fixed grain per pixel instead of rings
  for(int i=uZ;i<80;i++){ float h=map(ro+rd*t).x; res=min(res,6.0*h/t); t+=clamp(h*0.6,0.018,0.10); if(res<0.02||t>3.5)break; }
  return clamp(res,0.0,1.0);
}
float ao(vec3 p,vec3 n){
  float o=0.0,s=1.0;
  for(int i=1+uZ;i<=5;i++){ float h=0.045*float(i); o+=(h-map(p+n*h).x)*s; s*=0.72; }
  return clamp(1.0-2.4*o,0.0,1.0);
}
float hash(vec3 p){p=fract(p*0.3183099+0.1);p*=17.0;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float noise(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.0-2.0*f);
  return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}

vec3 shade(vec3 p,vec3 rd,float id){
  vec3 n=normal(p,0.0022);
  vec3 hp=H*(p-NECK)+NECK, hn=H*n;
  float rough=0.6, spec=0.04, wrap=0.15; vec3 alb=vec3(0.5), emit=vec3(0), sss=vec3(0);
  float occ=ao(p,n);
  occ=mix(occ,1.0,0.65*smoothstep(0.42,0.24,length(vec3(abs(hp.x),hp.y,hp.z)-vec3(EX,EY-0.04,0.86))));   // no bags under the eyes
  if(id<1.5||id>10.5&&id<11.5){
    alb=uSkin; wrap=0.45; spec=0.10; rough=0.45; sss=vec3(0.32,0.07,0.035);
    vec3 ap=vec3(abs(hp.x),hp.y,hp.z);
    float inHead=step(-1.15,hp.y);
    alb=mix(alb,alb*vec3(1.04,0.66,0.62),uBlush*exp(-dot(ap-vec3(0.50,-0.27,0.70),ap-vec3(0.50,-0.27,0.70))*26.0)*inHead);
    alb=mix(alb,alb*vec3(1.02,0.76,0.72),0.8*exp(-dot(hp-vec3(0,-0.25,1.02),hp-vec3(0,-0.25,1.02))*70.0)*inHead);
    float fr=smoothstep(0.66,0.80,noise(hp*26.0))*exp(-pow((hp.y+0.17)*5.5,2.0))*smoothstep(0.6,0.2,abs(ap.x-0.3))*step(0.5,hp.z);
    alb=mix(alb,alb*vec3(0.74,0.55,0.45),fr*0.55*inHead);
    if(id>10.5){ alb*=vec3(0.99,0.95,0.93); occ=mix(occ,1.0,0.6); vec3 q=vec3(abs(hp.x),hp.y,hp.z)-vec3(EX,EY,EZ);
      float edge=min(abs(q.y*cos(uEyes.x)-q.z*sin(uEyes.x)),1.0); alb=mix(vec3(0.07,0.025,0.02),alb,smoothstep(0.006,0.028,edge)); }
  } else if(id<2.5){
    vec3 q=vec3(abs(hp.x),hp.y,hp.z); float sx=hp.x<0.0?-1.0:1.0;
    vec3 c=vec3(sx*EX,EY,EZ); vec3 d=normalize(hp-c);
    vec3 g=normalize(vec3(uEyes.z-sx*0.035,uEyes.w,1.0));
    float a=acos(clamp(dot(d,g),-1.0,1.0));
    alb=vec3(0.86,0.84,0.82)*mix(1.0,0.72,smoothstep(0.55,1.25,a));
    if(a<0.50){ float r=a/0.50; vec3 t=d-g*dot(d,g); float ang=atan(t.y,t.x);
      vec3 iris=uIris*(0.75+0.5*noise(vec3(ang*14.0,r*5.0,1.0)))*mix(1.6,0.55,smoothstep(0.35,1.0,r));
      iris+=uIris*0.9*smoothstep(-0.2,-1.0,t.y/max(length(t),1e-4))*smoothstep(0.3,0.8,r);
      alb=mix(iris,vec3(0.012),smoothstep(0.50,0.44,r)); alb=mix(alb,uIris*0.18,smoothstep(0.86,1.0,r)); }
    wrap=0.4; spec=0.0;
    // lid shadow and catch lights
    vec3 q2=q-vec3(EX,EY,EZ); float under=q2.y*cos(uEyes.x)-q2.z*sin(uEyes.x);
    alb*=mix(0.45,1.0,smoothstep(0.0,0.075,-under));
    vec3 r=reflect(rd,n);
    emit+=vec3(1.0,0.96,0.9)*(pow(max(0.0,dot(r,normalize(vec3(-0.42,0.45,0.8)))),190.0)*1.6+pow(max(0.0,dot(r,normalize(vec3(0.5,-0.2,0.85)))),420.0)*0.6);
    occ=mix(occ,1.0,0.5);
  } else if(id<3.5){
    float a=atan(hp.x,hp.z+0.15);
    float st=noise(hp*24.0);
    float st2=noise(hp*7.0);
    alb=uHair*(0.62+0.55*st+0.35*st2);
    vec3 h=normalize(uKeyDir-rd);
    float band=exp(-pow((hn.y-0.42+0.16*(st-0.5))*6.0,2.0));
    emit+=uHair*uKey*band*(0.55+0.8*st)*max(0.0,dot(n,h))*0.9;
    wrap=0.35; spec=0.05; rough=0.3;
  } else if(id<4.5){ alb=uLip*(0.92+0.16*noise(vec3(hp.x*90.0,hp.y*20.0,0))); spec=0.22; rough=0.25; wrap=0.45; sss=vec3(0.18,0.03,0.03);
  } else if(id<5.5){ alb=vec3(0.80,0.76,0.68); spec=0.15; wrap=0.3; occ*=0.8;
  } else if(id<6.5){ alb=vec3(0.085,0.016,0.014); spec=0.02; occ*=0.6;
  } else if(id<7.5){ alb=uHair*0.55*(0.7+0.6*noise(vec3(hp.x*70.0,hp.y*190.0,0))); spec=0.03; wrap=0.3;
  } else if(id<8.5){ alb=uFrame; spec=0.9; rough=0.18; wrap=0.1;
  } else if(id<9.5){
    float cuff=0.0;
    float rib=sin(p.x*52.0+sin(p.y*3.0)*0.8), pur=sin(p.y*58.0+abs(fract(p.x*8.3)-0.5)*7.0);
    alb=uKnit*(0.88+0.09*rib+0.035*pur+0.18*(noise(p*38.0)-0.5));
        wrap=0.4; spec=0.015; rough=0.9;
    emit+=uKnit*uRim*pow(1.0-max(0.0,dot(n,-rd)),3.0)*0.18;
  } else { alb=vec3(0.4,0.25,0.12); spec=0.3; }

  float ndl=dot(n,uKeyDir);
  float dif=clamp((ndl+wrap)/(1.0+wrap),0.0,1.0); dif*=dif*(1.0+wrap*0.5);
  float sh=softShadow(p+n*0.03,uKeyDir);
  sh=mix(sh,1.0,(id>10.5||id>1.5&&id<2.5)?0.55:0.12);
  vec3 col=alb*uKey*dif*sh;
  col+=alb*sss*uKey*smoothstep(0.55,0.0,abs(ndl*sh-0.12))*(id>10.5?0.25:0.85);
  vec3 fd=normalize(vec3(-uKeyDir.x*0.9,0.05,0.75));
  col+=alb*uFill*clamp((dot(n,fd)+0.4)/1.4,0.0,1.0)*occ;
  col+=alb*uAmb*(0.55+0.45*n.y)*occ;
  col+=alb*uNeon*clamp(dot(n,normalize(vec3(0.2,0.3,1.0))),0.0,1.0)*occ;
  float fre=pow(1.0-clamp(dot(n,-rd),0.0,1.0),2.6);
  vec3 rimDir=normalize(vec3(-uKeyDir.x*1.2,0.45,-0.75));
  col+=uRim*(0.18+alb*1.4)*fre*clamp(dot(n,rimDir)+0.55,0.0,1.0)*occ;
  vec3 h=normalize(uKeyDir-rd);
  col+=uKey*spec*pow(max(0.0,dot(n,h)),mix(120.0,8.0,rough))*sh;
  col*=mix((id<1.5||id>10.5&&id<11.5)?0.72:0.45,1.0,occ);
  return col+emit;
}

void main(){
  H=transpose(rotY(uRot.x)*rotX(uRot.y)*rotZ(uRot.z));
  vec2 px=vec2(gl_FragCoord.x, uRes.y-gl_FragCoord.y)/uSS;    // picture pixels, y down
  vec3 tgt=vec3((px.x-uHead.x)/uS, (uHead.y-px.y)/uS, 0.0);
  mat3 cam=rotY(uYaw);
  vec3 ro=cam*vec3(0,0,15.0), rd=normalize(cam*tgt-ro);
  // bounding sphere
  vec3 oc=ro-vec3(0,-4.2,-0.1); float b=dot(oc,rd), c=dot(oc,oc)-6.0*6.0; float disc=b*b-c;
  if(disc<0.0){ frag=vec4(0); return; }
  float t=max(0.0,-b-sqrt(disc)), tmax=-b+sqrt(disc);
  float id=-1.0;
  for(int i=uZ;i<150;i++){
    vec2 m=map(ro+rd*t);
    if(m.x<0.0009){ id=m.y; break; }
    t+=m.x*0.82; if(t>tmax) break;
  }
  if(id<0.0){ frag=vec4(0); return; }
  vec3 col=shade(ro+rd*t,rd,id);
  col=(col*(2.51*col+0.03))/(col*(2.43*col+0.59)+0.14);      // filmic
  frag=vec4(pow(clamp(col,0.0,1.0),vec3(1.0/2.2)),1.0);
}`;

const Speaker = (() => {
  const SS = 1.5, W = 1080, H = 1920;
  const cv = document.createElement('canvas'); cv.width = W * SS; cv.height = H * SS;
  const gl = cv.getContext('webgl2', { premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: false });
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); return s; };
  const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(pr));
  gl.useProgram(pr); gl.uniform1i(gl.getUniformLocation(pr, 'uZ'), 0);
  const loc = (n) => gl.getUniformLocation(pr, n);
  const f = (n, v) => gl.uniform1f(loc(n), v);
  const v2 = (n, a) => gl.uniform2fv(loc(n), a), v3 = (n, a) => gl.uniform3fv(loc(n), a), v4 = (n, a) => gl.uniform4fv(loc(n), a);
  const out = document.createElement('canvas'); out.width = W; out.height = H;
  const octx = out.getContext('2d', { willReadFrequently: true });

  // s: {head:[x,y], scale, yaw, rot, mouth, eyes, brow, light:{dir,key,fill,rim,amb,neon}, look:{...}, arms:[left,right], glasses, blush}
  function draw(s) {
    gl.viewport(0, 0, cv.width, cv.height);
    v2('uRes', [cv.width, cv.height]); v2('uHead', s.head); f('uS', s.scale); f('uSS', SS); f('uYaw', s.yaw || 0);
    v3('uRot', s.rot); v4('uMouth', s.mouth); v4('uEyes', s.eyes); v4('uBrow', s.brow);
    const L = s.light, n = Math.hypot(...L.dir);
    v3('uKeyDir', L.dir.map((x) => x / n)); v3('uKey', L.key); v3('uFill', L.fill); v3('uRim', L.rim); v3('uAmb', L.amb); v3('uNeon', L.neon || [0, 0, 0]);
    for (const [k, v] of Object.entries(s.look)) v3('u' + k, v);
    f('uGlasses', s.glasses ? 1 : 0); f('uBlush', s.blush);
    const a = s.arms;
    for (const [u, key] of [['uEl', 'e'], ['uWr', 'w'], ['uHu', 'u'], ['uHn', 'n']]) gl.uniform3fv(loc(u + '[0]'), [...a[0][key], ...a[1][key]]);
    gl.uniform1fv(loc('uCurl[0]'), [a[0].c, a[1].c]); gl.uniform1fv(loc('uPoint[0]'), [a[0].p || 0, a[1].p || 0]);
    gl.disable(gl.SCISSOR_TEST); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.SCISSOR_TEST);
    for (let y = 0; y < cv.height; y += 192) { gl.scissor(0, y, cv.width, 192); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.finish(); }  // strips: never trips the driver watchdog
    octx.clearRect(0, 0, W, H); octx.imageSmoothingQuality = 'high'; octx.drawImage(cv, 0, 0, W, H);
    return out;
  }
  return { draw };
})();
