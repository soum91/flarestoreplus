#import <Foundation/Foundation.h>

// The resolver must ask the OS for a container, not manufacture a filesystem URL.
FOUNDATION_EXPORT NSString * _Nullable FSPSelectSharedGroup(
    NSString * _Nonnull requested,
    id _Nullable entitlementValue,
    NSURL * _Nullable (^ _Nonnull resolve)(NSString * _Nonnull));
