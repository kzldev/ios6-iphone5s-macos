// a5s_bbload: talks to the iPhone 5s modem's boot ROM (Qualcomm MDM9615; its firmware lives on the phone's disk and is loaded on every boot).
//   a5s_bbload info OUT             who are you: chip, serial, key hash (questions only)
//   a5s_bbload nonce FWDIR OUT      loads restoresbl1.mbn into the modem's RAM and reads the nonce a ticket has to be made for
//   a5s_bbload sign FWDIR OUT SECS  the same, then waits up to SECS for FWDIR/bbticket.der and carries on with the images
//   a5s_bbload boot FWDIR           normal start: sbl1.mbn, the saved ticket, the images
// The modem's own storage is never erased (the erase question is always answered with 0). OUT holds the modem's serial number: private.
#include <CoreFoundation/CoreFoundation.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
typedef unsigned io; typedef unsigned long long u64; extern CFMutableDictionaryRef IOServiceMatching(const char*); extern io IOServiceGetMatchingService(io,CFDictionaryRef); extern int IOServiceGetMatchingServices(io,CFDictionaryRef,io*);
extern io IOIteratorNext(io); extern int IOObjectRelease(io); extern CFTypeRef IORegistryEntryCreateCFProperty(io,CFStringRef,CFAllocatorRef,unsigned); extern int IORegistryEntrySetCFProperty(io,CFStringRef,CFTypeRef);
extern int IOServiceOpen(io,io,unsigned,io*); extern int IOServiceClose(io); extern unsigned mach_task_self_; extern int IOConnectCallMethod(io,unsigned,const u64*,unsigned,const void*,size_t,u64*,unsigned*,void*,size_t*);
static int num(io o,const char*n){ int v=-1; CFStringRef k=CFStringCreateWithCString(0,n,kCFStringEncodingUTF8); CFTypeRef x=IORegistryEntryCreateCFProperty(o,k,0,0); if(x){ CFNumberGetValue(x,kCFNumberSInt32Type,&v); CFRelease(x);} CFRelease(k); return v; }
static io U; static unsigned P[512]; static size_t N;
static int rdms=4000; static int rd(void){ u64 a[5]={1,rdms,rdms,0,0}; N=sizeof P; memset(P,0,sizeof P); return IOConnectCallMethod(U,6,a,5,0,0,0,0,P,&N); }
static int wr(const void*b,size_t n){ u64 a[5]={2,4000,4000,0,0}; return IOConnectCallMethod(U,7,a,5,b,n,0,0,0,0); }
static unsigned crc(const unsigned char*b,int n){ unsigned c=0xffff; while(n--){ c^=*b++; for(int i=0;i<8;i++) c=c&1?(c>>1)^0x8408:c>>1; } return c^0xffff; }
static int frame(const unsigned char*b,int n,unsigned char*o){ unsigned char t[1200]; memcpy(t,b,n); unsigned c=crc(b,n); t[n]=c; t[n+1]=c>>8; int k=0; o[k++]=0x7e; for(int i=0;i<n+2;i++) if(t[i]==0x7e||t[i]==0x7d){ o[k++]=0x7d; o[k++]=t[i]^0x20; } else o[k++]=t[i]; o[k++]=0x7e; return k; }
static int unframe(const unsigned char*b,int n,unsigned char*o){ int k=0,i=0; while(i<n&&b[i]==0x7e) i++; for(;i<n&&b[i]!=0x7e;i++) o[k++]=b[i]==0x7d&&i+1<n?b[++i]^0x20:b[i]; if(k<3||crc(o,k-2)!=(o[k-2]|o[k-1]<<8)) return -1; return k-2; }

static io BB; static u64 on=1; static char dir[400]; static FILE*of;
static io find(int pid){ io it=0,o,c=0; IOServiceGetMatchingServices(0,IOServiceMatching("IOUSBHostInterface"),&it); while(it&&(o=IOIteratorNext(it))){ if(!c&&num(o,"idVendor")==0x5c6&&num(o,"idProduct")==pid&&num(o,"bInterfaceNumber")<=0) if(IOServiceOpen(o,mach_task_self_,0,&c)) c=0; IOObjectRelease(o);} if(it) IOObjectRelease(it); return c; }
static void bus(void){ io it=0,o; IOServiceGetMatchingServices(0,IOServiceMatching("IOUSBHostDevice"),&it); while(it&&(o=IOIteratorNext(it))){ printf("  on the bus: %04x:%04x\n",num(o,"idVendor"),num(o,"idProduct")); IOObjectRelease(o);} if(it) IOObjectRelease(it); }
static int openusb(int tenths){ if(U){ IOConnectCallMethod(U,1,0,0,0,0,0,0,0,0); IOServiceClose(U); U=0; } while(tenths--){ if((U=find(0x9008))){ int r=IOConnectCallMethod(U,0,&on,1,0,0,0,0,0,0); if(!r) return 0; IOServiceClose(U); U=0; } usleep(100000); } puts("modem boot loader is not on the bus"); bus(); return -1; }
static void hex(const char*n,const void*p,size_t l){ if(!of) return; fprintf(of,"%s ",n); while(l--) fprintf(of,"%02x",*(const unsigned char*)p++); fputc('\n',of); fflush(of); }
static int ask(const unsigned char*q,int l,unsigned char*a){ static unsigned char o[5000]; int n=frame(q,l,o),r=wr(o,n); if(!r) r=rd(); if(r) return printf("  usb %#x\n",r),-1; return unframe((unsigned char*)P,N,a); }
static unsigned char*slurp(const char*n,size_t*l){ char p[600]; snprintf(p,sizeof p,"%s/%s",dir,n); FILE*f=fopen(p,"rb"); if(!f) return 0; fseek(f,0,2); *l=ftell(f); rewind(f); unsigned char*b=malloc(*l+16); if(fread(b+8,1,*l,f)!=*l) *l=0; fclose(f); return b; }
static int info(void){ static const struct { const char*n; unsigned char q[2]; int l; } Q[]={{"version",{0x0c},1},{"params",{0x07},1},{"serial",{0x16,0xdd},2},{"chipid",{0x17,0xdd},2},{"pkhash",{0x18,0xdd},2}}; int ok=0;
 for(int i=0;i<5;i++){ unsigned char a[2048]; int m=ask(Q[i].q,Q[i].l,a); if(m<1){ printf("%s: no answer\n",Q[i].n); continue; } printf("%s: type %#x, %d bytes\n",Q[i].n,a[0],m); hex(Q[i].n,a,m); ok++; } return ok==5?0:-1; }
static void hsic(const char*n){ io h=IOServiceGetMatchingService(0,IOServiceMatching("AppleUSBHSICDevice")); if(!h) return; CFStringRef k=CFStringCreateWithCString(0,n,kCFStringEncodingUTF8); int r=IORegistryEntrySetCFProperty(h,k,kCFBooleanTrue); printf("%s %#x\n",n,r); CFRelease(k); IOObjectRelease(h); }
static int first(const char*n){ size_t l; unsigned char*b=slurp(n,&l),q[1100],a[2048]; if(!b||!l) return printf("%s missing\n",n),-1; b+=8; unsigned at=0x2a000000;
 for(size_t o=0;o<l;){ unsigned c=l-o>1024?1024:l-o,v=at+o; q[0]=15; q[1]=v>>24;q[2]=v>>16;q[3]=v>>8;q[4]=v;q[5]=c>>8;q[6]=c; memcpy(q+7,b+o,c); int m=ask(q,c+7,a); if(m<1||a[0]!=2) return printf("%s: write at %#zx refused (%d, %#x)\n",n,o,m,a[0]),-1; o+=c; }
 q[0]=5;q[1]=at>>24;q[2]=at>>16;q[3]=at>>8;q[4]=at; unsigned char o[64]; int r=wr(o,frame(q,5,o)); printf("%s: %zu bytes in modem RAM, start sent (%#x)\n",n,l,r); if(r) return r; int m=rd()?0:unframe((unsigned char*)P,N,a); if(m>0&&a[0]==3){ printf("boot ROM refuses to start it, reason %#x\n",a[1]<<8|a[2]); return -1; } printf("answer to start: %d bytes, type %#x\n",m,m>0?a[0]:0); return 0; }
static int wrall(const void*b,size_t n){ const char*p=b; while(n){ size_t c=n>4096?4096:n; int r=wr(p,c); if(r) return r; p+=c; n-=c; } return 0; }
static const char*image(unsigned id){ switch(id){ case 22: return "sbl2.mbn"; case 23: return "rpm.mbn"; case 12: return "dsp2.mbn"; case 28: return "dsp3.mbn"; case 8: return "dsp1.mbn"; case 6: return "apps.mbn"; } return 0; } // Qualcomm image numbers, asked for in this order
static int sahara(int secs,int stop){ rdms=30000; int again=0;  unsigned last=~0u; size_t il=0; unsigned char*img=0; for(;;){ int r=rd(); if((unsigned)r==0xe00002eb||(unsigned)r==0xe00002c0||(unsigned)r==0xe0005000){ if(++again>6) return -1; printf("sahara: the modem reconnects\n"); sleep(1); if(openusb(100)) return -1; continue; } if(r||N<8) return printf("sahara: read %#x, %zu bytes\n",r,N),-1; unsigned c=P[0];
  if(c==1){ printf("sahara: hello ver %u min %u mode %u\n",P[2],P[3],P[5]); unsigned h[12]={2,48,P[2],P[2],0,P[5]}; r=wr(h,48); }
  else if(c==0xa0){ printf("sahara: erase storage? (indicator %u) answer: no\n",N>8?P[2]:0); unsigned h[4]={0xa1,16,0,0x48534943}; r=wr(h,16); }
  else if(c==0xa2){ printf("sahara: wants a ticket, query of %zu bytes\n",N); hex("manifestquery",P,N); if(stop) return 0; size_t l=0; unsigned char*t=0; for(int i=0;i<=secs&&!(t=slurp("bbticket.der",&l));i++) sleep(1); if(!t||!l) return puts("no bbticket.der"),-1; ((unsigned*)t)[0]=0xa3; ((unsigned*)t)[1]=l+8; printf("sahara: ticket, %zu bytes\n",l); r=wrall(t,l+8); }
  else if(c==0xa5){ hex("hashquery",P,N); unsigned h[3]={0xa6,12,1}; r=wr(h,12); puts("sahara: ticket accepted, hashes ok"); }
  else if(c==0xa4){ unsigned h[2]={5,8}; r=wr(h,8); puts("sahara: ticket stage finished"); }
  else if(c==3){ unsigned id=P[2],o=P[3],n=P[4]; if(id!=last){ char alt[24]; snprintf(alt,24,"image%u",id); const char*f=image(id); if(!f){ printf("sahara: image %u is new to me, waiting for a file called %s\n",id,alt); size_t q; unsigned char*t=0; for(int i=0;i<=secs&&!(t=slurp(alt,&q));i++) sleep(1); if(t){ free(t); f=alt; } } printf("sahara: wants image %u -> %s\n",id,f?f:"unknown"); if(img) free(img); img=f?slurp(f,&il):0; if(!img) return -1; last=id; } if(o+(size_t)n>il) return printf("sahara: read past the end (%u+%u of %zu)\n",o,n,il),-1; r=wrall(img+8+o,n); }
  else if(c==4){ printf("sahara: image %u done, status %u\n",P[2],P[3]); if(P[3]) return -1; unsigned h[2]={5,8}; r=wr(h,8); }
  else if(c==6){ printf("sahara: done, status %u\n",P[2]); if(P[2]==1) return 1; bus(); }
  else { printf("sahara: unknown packet %u (%u %u %u)\n",c,P[1],P[2],P[3]); return -1; }
  if(r) return printf("sahara: write %#x\n",r),-1; } }
int main(int c,char**v){ setvbuf(stdout,0,_IONBF,0); umask(077); if(c<3) return 1; int in=!strcmp(v[1],"info"),no=!strcmp(v[1],"nonce"),si=!strcmp(v[1],"sign"),bo=!strcmp(v[1],"boot"),re=!strcmp(v[1],"resume"); if(!in&&!no&&!si&&!bo&&!re) return 1; if((no&&c<4)||(si&&c<5)) return 1;
 if(!in) snprintf(dir,sizeof dir,"%s",v[2]); if(in||no||si){ of=fopen(v[in?2:3],"w"); if(!of) return perror("output"),1; }
 int r=IOServiceOpen(IOServiceGetMatchingService(0,IOServiceMatching("AppleBaseband")),mach_task_self_,0,&BB); if(!r) r=IOConnectCallMethod(BB,5,0,0,0,0,0,0,0,0); if(r) return printf("AppleBaseband is in use or missing (%#x): stop CommCenter first\n",r),1;
 if(re){ if(openusb(20)) return 2; r=sahara(600,0); printf("result %d\n",r); return r<0; }
 IOConnectCallMethod(BB,0,0,0,0,0,0,0,0,0); sleep(1); IOConnectCallMethod(BB,1,&on,1,0,0,0,0,0,0); usleep(500000); hsic("StartDevice");
 if(openusb(80)) return 2; r=info(); if(in||r) return r?3:0; if(first(bo?"sbl1.mbn":"restoresbl1.mbn")) return 4; usleep(700000); if(openusb(80)) return 5;
 r=sahara(si?atoi(v[4]):600,no); printf("result %d\n",r); if(no) IOConnectCallMethod(BB,0,0,0,0,0,0,0,0,0); IOConnectCallMethod(BB,6,0,0,0,0,0,0,0,0); return r<0?6:0; }
