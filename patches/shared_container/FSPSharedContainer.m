// Author: soum91. Resolve re-signed App Groups without changing sandbox rights.
#import "FSPSharedContainer.h"
#import <CoreFoundation/CoreFoundation.h>
#import <dispatch/dispatch.h>
#import <dlfcn.h>
#import <objc/runtime.h>

static NSString *const FSPOriginalGroup = @"group.com.Flare.FlareStore";

NSString *FSPSelectSharedGroup(NSString *requested, id entitlementValue,
                             NSURL *(^resolve)(NSString *)) {
    // Existing valid containers always win. Never migrate or delete user data.
    if (resolve(requested)) return requested;
    if (![requested isEqualToString:FSPOriginalGroup] ||
        ![entitlementValue isKindOfClass:NSArray.class]) return nil;
    NSMutableSet<NSString *> *groups = [NSMutableSet new];
    for (id value in (NSArray *)entitlementValue) {
        if ([value isKindOfClass:NSString.class] &&
            [value hasPrefix:@"group."] && [value length] > 6 &&
            [value rangeOfString:@"*"].location == NSNotFound &&
            ![value isEqualToString:requested]) [groups addObject:value];
    }
    // The app and extensions use identical ordering, independent of array order.
    for (NSString *group in [[groups allObjects] sortedArrayUsingSelector:@selector(compare:)]) {
        if (resolve(group)) return group;
    }
    return nil;
}

static id FSPActualGroupEntitlement(void) {
    // The embedded profile is an allowlist, not the process's actual entitlements.
    // Resolve dynamically because some SDKs do not declare SecTask on iOS.
    typedef CFTypeRef (*CreateTask)(CFAllocatorRef);
    typedef CFTypeRef (*CopyValue)(CFTypeRef, CFStringRef, CFErrorRef *);
    CreateTask create = (CreateTask)dlsym(RTLD_DEFAULT, "SecTaskCreateFromSelf");
    CopyValue copy = (CopyValue)dlsym(RTLD_DEFAULT, "SecTaskCopyValueForEntitlement");
    if (!create || !copy) return nil;
    CFTypeRef task = create(kCFAllocatorDefault);
    if (!task) return nil;
    CFTypeRef value = copy(task, CFSTR("com.apple.security.application-groups"), NULL);
    CFRelease(task);
    return CFBridgingRelease(value);
}

static NSURL *(*FSPOriginalContainer)(id, SEL, NSString *);
// Preserve init-family ownership when installing a C function as its IMP.
typedef id (*FSPInitSuiteIMP)(id __attribute__((ns_consumed)), SEL, NSString *)
    __attribute__((ns_returns_retained));
static FSPInitSuiteIMP FSPOriginalSuite;

static NSString *FSPMappedGroup(NSFileManager *manager) {
    static NSString *selected;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        selected = FSPSelectSharedGroup(FSPOriginalGroup, FSPActualGroupEntitlement(),
            ^NSURL *(NSString *group) {
                return FSPOriginalContainer(manager,
                    @selector(containerURLForSecurityApplicationGroupIdentifier:), group);
            });
    });
    return selected;
}

static NSURL *FSPContainer(id manager, SEL selector, NSString *group) {
    if (![group isEqualToString:FSPOriginalGroup])
        return FSPOriginalContainer(manager, selector, group);
    NSString *mapped = FSPMappedGroup(manager);
    return FSPOriginalContainer(manager, selector, mapped ?: group);
}

static id FSPSuite(id __attribute__((ns_consumed)) defaults, SEL selector, NSString *suite)
    __attribute__((ns_returns_retained));
static id FSPSuite(id __attribute__((ns_consumed)) defaults, SEL selector, NSString *suite) {
    if ([suite isEqualToString:FSPOriginalGroup]) {
        NSString *mapped = FSPMappedGroup(NSFileManager.defaultManager);
        if (mapped) suite = mapped;
    }
    return FSPOriginalSuite(defaults, selector, suite);
}

#ifndef FSP_TESTING
__attribute__((constructor)) static void FSPInstallSharedContainer(void) {
    @autoreleasepool {
        Method container = class_getInstanceMethod(NSFileManager.class,
            @selector(containerURLForSecurityApplicationGroupIdentifier:));
        Method suite = class_getInstanceMethod(NSUserDefaults.class,
            @selector(initWithSuiteName:));
        if (!container || !suite) return;
        FSPOriginalContainer = (void *)method_getImplementation(container);
        FSPOriginalSuite = (void *)method_getImplementation(suite);
        method_setImplementation(container, (IMP)FSPContainer);
        method_setImplementation(suite, (IMP)FSPSuite);
    }
}
#endif
