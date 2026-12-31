#import "FSPSharedContainer.h"

static int checks;
static void check(BOOL condition, NSString *label) {
    checks++;
    if (!condition) {
        NSLog(@"FAIL: %@", label);
        exit(1);
    }
}

int main(void) {
    @autoreleasepool {
        NSString *original = @"group.com.Flare.FlareStore";
        NSURL *url = [NSURL fileURLWithPath:@"/test-only/container"];
        NSURL *(^all)(NSString *) = ^NSURL *(NSString *g) { return url; };
        NSURL *(^none)(NSString *) = ^NSURL *(NSString *g) { return nil; };
        NSURL *(^allowed)(NSString *) = ^NSURL *(NSString *g) {
            return [g hasPrefix:@"group.test."] ? url : nil;
        };
        check([FSPSelectSharedGroup(original, @[@"group.test.1"], all) isEqual:original],
              @"preserve original accessible container");
        check([FSPSelectSharedGroup(original, @[@"group.test.2", @"group.test.1"], allowed)
               isEqual:@"group.test.1"], @"deterministic actual-entitlement fallback");
        check([FSPSelectSharedGroup(original, @[@"group.test.1", @"group.test.2"], allowed)
               isEqual:@"group.test.1"], @"extension ordering matches app ordering");
        check(FSPSelectSharedGroup(original, @[@"group.test.1"], none) == nil,
              @"never return a container the OS denies");
        check(FSPSelectSharedGroup(original, @[], allowed) == nil, @"stripped entitlements fail closed");
        check(FSPSelectSharedGroup(original, nil, allowed) == nil, @"missing entitlement fails closed");
        check(FSPSelectSharedGroup(original, @"group.test.1", allowed) == nil,
              @"malformed entitlement fails closed");
        check(FSPSelectSharedGroup(@"group.unrelated.app", @[@"group.test.1"], allowed) == nil,
              @"unrelated group is not remapped");
        check([FSPSelectSharedGroup(@"group.unrelated.app", nil, all) isEqual:@"group.unrelated.app"],
              @"unrelated working group preserved");
        check([FSPSelectSharedGroup(original,
               @[@1, @"bad", @"group.*", @"group.", @"group.test.2", @"group.test.2"], allowed)
               isEqual:@"group.test.2"], @"filter malformed identifiers and deduplicate");
        NSMutableArray *attempts = [NSMutableArray new];
        NSString *picked = FSPSelectSharedGroup(original, @[@"group.test.2", @"group.test.1"],
            ^NSURL *(NSString *g) {
                [attempts addObject:g];
                return [g isEqual:@"group.test.2"] ? url : nil;
            });
        check([picked isEqual:@"group.test.2"], @"skip denied entitled group");
        check([attempts isEqual:@[original, @"group.test.1", @"group.test.2"]],
              @"only original and actual entitled identifiers are probed");
        printf("PASS: %d shared-container policy checks\n", checks);
    }
    return 0;
}
