package app

import (
	"net"
	"unsafe"

	"golang.org/x/sys/windows"
)

// gateway returns the address of the home router.
func gateway() string {
	size := uint32(32 << 10)
	for range 3 {
		buf := make([]byte, size)
		first := (*windows.IpAdapterAddresses)(unsafe.Pointer(&buf[0]))
		err := windows.GetAdaptersAddresses(windows.AF_INET, windows.GAA_FLAG_INCLUDE_GATEWAYS, 0, first, &size)
		if err == windows.ERROR_BUFFER_OVERFLOW {
			continue
		}
		if err != nil {
			return ""
		}
		best, metric := "", ^uint32(0)
		for a := first; a != nil; a = a.Next {
			if a.OperStatus != windows.IfOperStatusUp || a.FirstGatewayAddress == nil {
				continue
			}
			ip := a.FirstGatewayAddress.Address.IP()
			if ip != nil && ip.To4() != nil && !ip.Equal(net.IPv4zero) && a.Ipv4Metric < metric {
				best, metric = ip.String(), a.Ipv4Metric
			}
		}
		return best
	}
	return ""
}
