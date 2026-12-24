# My first NetFuse Python revision

project_name = "NetFuse"
version = 1.0
is_under_development = True
total_networks = 3

print("Project:", project_name)
print("Version:", version)
print("Under development:", is_under_development)
print("Networks:", total_networks)


name = input("Enter Your Network Adapter Name: ")
download = int(input("Enter Download Speed (Mbps): "))
upload = int(input("Enter Upload Speed (Mbps): "))
total = download + upload;

print(f"Adapter Name: {name}")
print(f"Download Speed: {download} Mbps")
print(f"Upload Speed: {upload} Mbps")
print(f"Total Speed: {total} Mbps")  