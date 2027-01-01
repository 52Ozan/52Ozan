package signal

import (
	"fmt"
	"unsafe"

	"golang.org/x/sys/windows"
)

var (
	wlanapi            = windows.NewLazySystemDLL("wlanapi.dll")
	procOpenHandle     = wlanapi.NewProc("WlanOpenHandle")
	procCloseHandle    = wlanapi.NewProc("WlanCloseHandle")
	procEnumInterfaces = wlanapi.NewProc("WlanEnumInterfaces")
	procQueryInterface = wlanapi.NewProc("WlanQueryInterface")
	procFreeMemory     = wlanapi.NewProc("WlanFreeMemory")
)

const (
	stateConnected = 1
	opcodeRSSI     = 0x10000102 // wlan_intf_opcode_rssi, a LONG in dBm
)

// wlanInterface mirrors WLAN_INTERFACE_INFO.
type wlanInterface struct {
	GUID        windows.GUID
	Description [256]uint16
	State       uint32
}

// wlanInterfaceList mirrors WLAN_INTERFACE_INFO_LIST.
type wlanInterfaceList struct {
	Count, Index uint32
	First        wlanInterface
}

type windowsReader struct{ handle uintptr }

func Open() (Reader, error) {
	if err := wlanapi.Load(); err != nil {
		return nil, ErrNoWifi
	}
	var version uint32
	var h uintptr
	if code, _, _ := procOpenHandle.Call(2, 0, uintptr(unsafe.Pointer(&version)), uintptr(unsafe.Pointer(&h))); code != 0 {
		return nil, ErrNoWifi // the Wi-Fi service is not running
	}
	return &windowsReader{handle: h}, nil
}

func (r *windowsReader) Read() (int, error) {
	var list *wlanInterfaceList
	if code, _, _ := procEnumInterfaces.Call(r.handle, 0, uintptr(unsafe.Pointer(&list))); code != 0 || list == nil {
		return 0, fmt.Errorf("Windows did not list the Wi-Fi adapters (error %d)", code)
	}
	defer procFreeMemory.Call(uintptr(unsafe.Pointer(list)))
	for _, ifi := range unsafe.Slice(&list.First, list.Count) {
		if ifi.State != stateConnected {
			continue
		}
		var size uint32
		var value *int32
		code, _, _ := procQueryInterface.Call(r.handle, uintptr(unsafe.Pointer(&ifi.GUID)), opcodeRSSI, 0,
			uintptr(unsafe.Pointer(&size)), uintptr(unsafe.Pointer(&value)), 0)
		if code != 0 || value == nil {
			return 0, fmt.Errorf("Windows did not give the signal strength (error %d)", code)
		}
		dbm := int(*value)
		procFreeMemory.Call(uintptr(unsafe.Pointer(value)))
		if plausible(dbm) {
			return dbm, nil
		}
	}
	return 0, ErrNoWifi
}

func (r *windowsReader) Close() { procCloseHandle.Call(r.handle, 0) }
