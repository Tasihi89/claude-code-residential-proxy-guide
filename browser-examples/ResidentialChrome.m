#import <Cocoa/Cocoa.h>
#include <sys/sysctl.h>
#include <signal.h>
#include <arpa/inet.h>
#include <errno.h>

static NSString *const proxyServer = @"socks5h://127.0.0.1:17897";
static NSString *const chromeApp = @"/Applications/Google Chrome.app";

static NSString *run(NSString *program, NSArray<NSString *> *args, int *status) {
    NSTask *task = [NSTask new];
    task.executableURL = [NSURL fileURLWithPath:program];
    task.arguments = args;
    NSPipe *pipe = [NSPipe pipe];
    task.standardOutput = pipe;
    task.standardError = NSFileHandle.fileHandleWithNullDevice;
    *status = -1;
    if (![task launchAndReturnError:nil]) return nil;
    NSData *result = [pipe.fileHandleForReading readDataToEndOfFile];
    [task waitUntilExit];
    *status = task.terminationStatus;
    return [[NSString alloc] initWithData:result encoding:NSUTF8StringEncoding];
}

static NSString *validateExit(NSString *proxy, NSString *url, NSString *protocol, NSString *expected) {
    int status;
    NSString *body = run(@"/usr/bin/curl", @[@"-q", @"--fail", @"--silent",
        @"--noproxy", @"", @"--proxy", proxy, @"--proto", protocol,
        @"--connect-timeout", @"4", @"--max-time", @"10", url], &status);
    if (status != 0 || !body.length)
        return @"无法通过住宅代理确认出口。请检查 Clash 和住宅线路，恢复后重新打开。";
    if (![[body stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet] isEqual:expected])
        return @"住宅出口与本机记录不符。本次没有打开网页，请先检查 Clash。";
    return nil;
}

// Read argv as separate strings, including options that contain spaces. Avoid reading the process environment.
static NSArray<NSString *> *argumentsForPID(pid_t pid) {
    int argmax = 0;
    size_t size = sizeof(argmax);
    if (sysctlbyname("kern.argmax", &argmax, &size, NULL, 0) != 0 || argmax <= 0) return nil;
    NSMutableData *data = [NSMutableData dataWithLength:(NSUInteger)argmax];
    int mib[] = { CTL_KERN, KERN_PROCARGS2, pid };
    size = data.length;
    if (sysctl(mib, 3, data.mutableBytes, &size, NULL, 0) != 0 || size <= sizeof(int)) return nil;
    const char *base = data.bytes, *end = base + size, *p = base + sizeof(int);
    int argc = 0;
    memcpy(&argc, base, sizeof(argc));
    while (p < end && *p) ++p;  // executable path
    while (p < end && !*p) ++p;
    NSMutableArray *args = [NSMutableArray array];
    for (int i = 0; i < argc && p < end; ++i) {
        const char *terminator = memchr(p, 0, (size_t)(end - p));
        if (!terminator) return nil;
        NSString *arg = [[NSString alloc] initWithBytes:p length:(NSUInteger)(terminator - p) encoding:NSUTF8StringEncoding];
        if (!arg) return nil;
        [args addObject:arg];
        p = terminator + 1;
    }
    return args.count == (NSUInteger)argc ? args : nil;
}

static BOOL matchesOptions(NSArray<NSString *> *args, NSArray<NSString *> *flags) {
    for (NSString *flag in flags) {
        NSString *key = [flag componentsSeparatedByString:@"="].firstObject;
        NSUInteger count = 0;
        for (NSString *arg in args) {
            if ([arg isEqual:key] || [arg hasPrefix:[key stringByAppendingString:@"="]]) {
                if (![arg isEqual:flag]) return NO;
                count++;
            }
        }
        if (count != 1) return NO;
    }
    for (NSString *arg in args) {
        NSString *key = [arg componentsSeparatedByString:@"="].firstObject;
        if ([@[@"--no-proxy-server", @"--proxy-auto-detect", @"--proxy-pac-url", @"--proxy-bypass-list"] containsObject:key])
            return NO;
    }
    return YES;
}

static NSString *validateExisting(NSString *profile, NSArray<NSString *> *flags) {
    NSString *lock = [profile stringByAppendingPathComponent:@"SingletonLock"];
    NSString *target = [NSFileManager.defaultManager destinationOfSymbolicLinkAtPath:lock error:nil];
    if (!target && [[NSFileManager defaultManager] fileExistsAtPath:lock])
        return @"Chrome 资料目录包含无法识别的锁。";
    if (!target) {
        // A running Chrome normally holds this lock. During startup, or if it was removed,
        // check the live browser processes before forwarding a URL to an existing profile.
        NSString *profileArg = [@"--user-data-dir=" stringByAppendingString:profile];
        for (NSRunningApplication *app in [NSRunningApplication runningApplicationsWithBundleIdentifier:@"com.google.Chrome"]) {
            NSArray *args = argumentsForPID(app.processIdentifier);
            if (!args) return @"无法确认现有 Chrome 进程的状态。请稍后重试。";
            if ([args containsObject:profileArg] && !matchesOptions(args, flags))
                return @"专用 Chrome 尚未完成安全启动。请保存专用窗口的工作，在该窗口按 ⌘Q 后重新打开此入口。";
        }
        return nil;
    }
    NSRange dash = [target rangeOfString:@"-" options:NSBackwardsSearch];
    if (dash.location == NSNotFound) return @"无法确认专用 Chrome 的运行状态，请退出专用 Chrome 后重试。";
    int pid = [[target substringFromIndex:NSMaxRange(dash)] intValue];
    if (pid <= 0) return @"无法确认专用 Chrome 的运行状态，请退出专用 Chrome 后重试。";
    if (kill(pid, 0) == -1) return @"专用 Chrome 遗留的锁无法核实。请先确认该资料目录没有被使用并排查异常退出。";
    NSArray *args = argumentsForPID(pid);
    NSString *executable = [chromeApp stringByAppendingPathComponent:@"Contents/MacOS/Google Chrome"];
    NSString *requiredProfile = [@"--user-data-dir=" stringByAppendingString:profile];
    if (![args.firstObject isEqual:executable] || ![args containsObject:requiredProfile] || !matchesOptions(args, flags)) {
        return @"已打开的专用 Chrome 使用旧参数或未通过校验。请保存专用窗口的工作，在该窗口按 ⌘Q 后重新打开此入口。";
    }
    return nil;
}

static NSString *destinationForArgument(NSString *arg) {
    NSURL *url = [NSURL URLWithString:arg];
    if (![@[@"http", @"https"] containsObject:url.scheme.lowercaseString] || !url.host.length) return nil;
    return arg;
}

static NSString *launch(NSString *arg) {
    NSString *destination = destinationForArgument(arg);
    if (!destination) return @"此入口只接受 HTTP 或 HTTPS 网页。";
    NSString *root = [NSHomeDirectory() stringByAppendingPathComponent:@"Library/Application Support/ResidentialRoute"];
    NSString *expectedPath = [root stringByAppendingPathComponent:@"expected-ip"];
    NSString *expected = [[NSString stringWithContentsOfFile:expectedPath encoding:NSUTF8StringEncoding error:nil]
        stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
    struct in_addr ipv4;
    if (!expected.length || inet_pton(AF_INET, expected.UTF8String, &ipv4) != 1)
        return @"请在 expected-ip 里填写自己的固定住宅 IPv4。";
    NSString *dir = [root stringByAppendingPathComponent:@"ChromeProfile"];
    if (![NSFileManager.defaultManager createDirectoryAtPath:dir withIntermediateDirectories:YES
        attributes:@{NSFilePosixPermissions:@0700} error:nil])
        return @"无法创建专用 Chrome 资料目录。";
    NSURL *flagsURL = [NSBundle.mainBundle URLForResource:@"ChromeFlags" withExtension:@"json"];
    NSData *data = flagsURL ? [NSData dataWithContentsOfURL:flagsURL] : nil;
    NSArray *flags = data ? [NSJSONSerialization JSONObjectWithData:data options:0 error:nil] : nil;
    NSArray *required = @[@"--proxy-server=socks5://127.0.0.1:17897",
        @"--host-resolver-rules=EXCLUDE localhost, MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
        @"--disable-quic", @"--force-webrtc-ip-handling-policy=disable_non_proxied_udp"];
    if (![flags isKindOfClass:NSArray.class]) return @"无法读取专用 Chrome 的启动参数。";
    for (id flag in flags) {
        if (![flag isKindOfClass:NSString.class] || ![flag hasPrefix:@"--"] || [flag hasPrefix:@"--user-data-dir"])
            return @"专用 Chrome 的启动参数无效。";
    }
    if (!matchesOptions(flags, required))
        return @"专用 Chrome 的代理或解析参数缺失或冲突，请先检查启动器。";

    NSString *error = validateExit(proxyServer, @"https://api.ipify.org", @"=https", expected);
    if (error) return error;
    error = validateExisting(dir, flags);
    if (error) return error;
    NSMutableArray *args = [@[@"-n", @"-a", chromeApp, @"--args", [@"--user-data-dir=" stringByAppendingString:dir]] mutableCopy];
    [args addObjectsFromArray:flags];
    [args addObject:destination];
    int status;
    run(@"/usr/bin/open", args, &status);
    return status == 0 ? nil : @"无法打开专用 Chrome，请检查 Google Chrome 是否已安装。";
}

#ifndef ENTRY_TEST
int main(int argc, const char **argv) {
    @autoreleasepool {
        NSString *arg = argc == 1 ? @"https://api.ipify.org/" : (argc == 2 ? [NSString stringWithUTF8String:argv[1]] : nil);
        NSString *error = arg ? launch(arg) : @"无效的启动请求。";
        if (!error) return 0;
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        [NSApp activateIgnoringOtherApps:YES];
        NSAlert *alert = [NSAlert new];
        alert.messageText = @"专用 Chrome 未打开";
        alert.informativeText = error;
        [alert addButtonWithTitle:@"知道了"];
        [alert runModal];
        return 1;
    }
}
#endif
