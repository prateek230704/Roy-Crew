"""Predefined penetration testing workflow templates for ROYCREW."""

WORKFLOWS = {
    "recon": {
        "name": "Reconnaissance",
        "description": "Comprehensive target reconnaissance and information gathering",
        "steps": [
            {
                "name": "Passive Reconnaissance",
                "prompt": (
                    "Perform passive reconnaissance on {target}. "
                    "Gather WHOIS information, DNS records, subdomain enumeration, "
                    "certificate transparency logs, and any publicly available information. "
                    "Use tools like Amass, Assetfinder, and cert-transparency if available."
                ),
            },
            {
                "name": "Port Scanning",
                "prompt": (
                    "Perform a comprehensive port scan on {target}. "
                    "Start with a fast scan of common ports, then do a detailed scan "
                    "of discovered open ports. Use Nmap or Masscan."
                ),
            },
            {
                "name": "Service Enumeration",
                "prompt": (
                    "Enumerate services discovered on {target} from the port scan results. "
                    "Identify service versions, banners, and potential technologies. "
                    "Use Nmap service detection and HTTPx for web services."
                ),
            },
            {
                "name": "Technology Detection",
                "prompt": (
                    "Identify technologies, frameworks, and CMS platforms used on {target}. "
                    "Analyze HTTP headers, web page content, and JavaScript libraries. "
                    "Use HTTPx and manual analysis."
                ),
            },
            {
                "name": "Reconnaissance Summary",
                "prompt": (
                    "Summarize all reconnaissance findings for {target}. "
                    "Create a target profile including: IP addresses, open ports, "
                    "services, technologies, subdomains, and potential attack surface. "
                    "Prioritize findings by potential impact."
                ),
            },
        ],
    },
    "webapp": {
        "name": "Web Application Assessment",
        "description": "Web application vulnerability assessment and testing",
        "steps": [
            {
                "name": "Web Discovery",
                "prompt": (
                    "Discover web application endpoints on {target}. "
                    "Perform directory brute-forcing with FFUF, web crawling with Katana, "
                    "and parameter discovery with Arjun."
                ),
            },
            {
                "name": "Vulnerability Scanning",
                "prompt": (
                    "Run vulnerability scans against {target} web application. "
                    "Use Nuclei with relevant templates for web vulnerabilities. "
                    "Focus on OWASP Top 10 categories."
                ),
            },
            {
                "name": "SQL Injection Testing",
                "prompt": (
                    "Test discovered endpoints on {target} for SQL injection vulnerabilities. "
                    "Use SQLMap on parameters identified during discovery. "
                    "Test both GET and POST parameters."
                ),
            },
            {
                "name": "Authentication Testing",
                "prompt": (
                    "Test authentication mechanisms on {target}. "
                    "Check for default credentials, weak password policies, "
                    "session management issues, and brute force resistance. "
                    "Use Hydra if brute force testing is authorized."
                ),
            },
            {
                "name": "SSL/TLS Analysis",
                "prompt": (
                    "Analyze SSL/TLS configuration on {target}. "
                    "Check for weak ciphers, expired certificates, "
                    "and protocol vulnerabilities. Use SSL Scanner."
                ),
            },
            {
                "name": "Web Assessment Summary",
                "prompt": (
                    "Compile all web application assessment findings for {target}. "
                    "Categorize vulnerabilities by OWASP Top 10 and CVSS severity. "
                    "Provide remediation recommendations for each finding."
                ),
            },
        ],
    },
    "network": {
        "name": "Network Infrastructure Assessment",
        "description": "Network-level security assessment and testing",
        "steps": [
            {
                "name": "Network Discovery",
                "prompt": (
                    "Discover live hosts and network topology around {target}. "
                    "Perform host discovery, identify network ranges, "
                    "and map the network architecture. Use Nmap and Masscan."
                ),
            },
            {
                "name": "Full Port Scan",
                "prompt": (
                    "Perform a full port scan (all 65535 ports) on {target}. "
                    "Use Masscan for speed, then Nmap for detailed service detection "
                    "on discovered ports."
                ),
            },
            {
                "name": "Service Vulnerability Scan",
                "prompt": (
                    "Scan discovered services on {target} for known vulnerabilities. "
                    "Use Nuclei with network templates and Nmap vulnerability scripts. "
                    "Check for CVEs associated with discovered service versions."
                ),
            },
            {
                "name": "Network Assessment Summary",
                "prompt": (
                    "Summarize network infrastructure assessment for {target}. "
                    "List all discovered hosts, open ports, services, and vulnerabilities. "
                    "Provide a risk rating and remediation priorities."
                ),
            },
        ],
    },
    "full": {
        "name": "Full Penetration Test",
        "description": "Comprehensive penetration test combining all phases",
        "steps": [
            {
                "name": "Scope Confirmation",
                "prompt": (
                    "Confirm the scope of the penetration test for {target}. "
                    "Outline what will be tested, any limitations, "
                    "and the rules of engagement."
                ),
            },
            {
                "name": "Reconnaissance",
                "prompt": (
                    "Perform comprehensive reconnaissance on {target}. "
                    "Gather all available information through passive and active means. "
                    "Use Amass, Assetfinder, cert-transparency, Nmap, and HTTPx."
                ),
            },
            {
                "name": "Scanning & Enumeration",
                "prompt": (
                    "Perform detailed scanning and enumeration of {target}. "
                    "Full port scan, service detection, web discovery, "
                    "and technology identification. Use Nmap, Masscan, FFUF, Katana."
                ),
            },
            {
                "name": "Vulnerability Assessment",
                "prompt": (
                    "Conduct vulnerability assessment on {target}. "
                    "Use Nuclei for template-based scanning, SQLMap for injection testing, "
                    "SSL Scanner for TLS analysis. Cross-reference with known CVEs."
                ),
            },
            {
                "name": "Exploitation",
                "prompt": (
                    "Based on identified vulnerabilities on {target}, "
                    "attempt exploitation of confirmed vulnerabilities. "
                    "Use Metasploit and manual techniques. "
                    "Document each exploitation attempt with evidence."
                ),
            },
            {
                "name": "Post-Exploitation",
                "prompt": (
                    "If exploitation was successful on {target}, "
                    "assess post-exploitation impact. Check for privilege escalation paths, "
                    "lateral movement opportunities, and data exposure. "
                    "Document the full attack chain."
                ),
            },
            {
                "name": "Final Report",
                "prompt": (
                    "Generate a comprehensive penetration testing report for {target}. "
                    "Include executive summary, methodology, all findings with severity ratings, "
                    "evidence, attack chains, and detailed remediation recommendations."
                ),
            },
        ],
    },
}
