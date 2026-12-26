import Threes.Contacts
namespace Threes.Contacts
set_option maxRecDepth 100000
set_option maxHeartbeats 0
theorem allTriples : coverable 3 = allowed := by decide +kernel
theorem noFour : coverable 4 = [] := by decide +kernel
end Threes.Contacts
