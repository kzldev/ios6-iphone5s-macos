/* avplay FILE SECONDS: plays a file through AVPlayer (decoded in mediaserverd, as for every app) and counts the pictures that arrive */
#import <AVFoundation/AVFoundation.h>
#import <CoreMedia/CoreMedia.h>
int main(int c, char **v) { @autoreleasepool {
    setvbuf(stdout, 0, _IOLBF, 0);
    AVPlayerItem *it = [AVPlayerItem playerItemWithURL:[NSURL fileURLWithPath:[NSString stringWithUTF8String:v[1]]]];
    AVPlayerItemVideoOutput *o = [[AVPlayerItemVideoOutput alloc] initWithPixelBufferAttributes:[NSDictionary dictionaryWithObject:[NSNumber numberWithInt:'420v'] forKey:(id)kCVPixelBufferPixelFormatTypeKey]];
    [it addOutput:o]; AVPlayer *p = [AVPlayer playerWithPlayerItem:it]; [p play]; NSDate *t0 = [NSDate date]; int n = 0; double a = 0, z = 0;
    while (-[t0 timeIntervalSinceNow] < atof(v[2])) {
        [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.004]];
        CMTime t = [it currentTime]; if (![o hasNewPixelBufferForItemTime:t]) continue;
        CVPixelBufferRef b = [o copyPixelBufferForItemTime:t itemTimeForDisplay:NULL]; if (!b) continue;
        z = CMTimeGetSeconds(t); if (!n++) { a = z; printf("first picture %zux%zu\n", CVPixelBufferGetWidth(b), CVPixelBufferGetHeight(b)); } CVPixelBufferRelease(b);
    }
    printf("status %d error %s; %d pictures over %.1f s of film = %.1f/s\n", (int)it.status, [[it.error description] UTF8String] ?: "none", n, z - a, z > a ? n / (z - a) : 0);
} return 0; }
