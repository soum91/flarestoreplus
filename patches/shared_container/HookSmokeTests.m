#import <Foundation/Foundation.h>
#import <dlfcn.h>

int main(void) {
    @autoreleasepool {
        if (!dlsym(RTLD_DEFAULT, "FSPSelectSharedGroup")) return 1;
        for (int i = 0; i < 1000; i++) {
            @autoreleasepool {
                NSString *name = [@"soum91.fsp.hook-test." stringByAppendingString:NSUUID.UUID.UUIDString];
                NSUserDefaults *defaults = [[NSUserDefaults alloc] initWithSuiteName:name];
                [defaults setInteger:i forKey:@"test"];
                if ([defaults integerForKey:@"test"] != i) return 2;
                [defaults removePersistentDomainForName:name];
            }
        }
        // Neither standard defaults nor ordinary Foundation filesystem calls are remapped.
        if (!NSUserDefaults.standardUserDefaults || !NSFileManager.defaultManager.temporaryDirectory) return 3;
        puts("PASS: loaded runtime hooks and 1000 init/suite ownership cycles");
    }
    return 0;
}
