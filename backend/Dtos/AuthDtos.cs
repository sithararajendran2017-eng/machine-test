using System.ComponentModel.DataAnnotations;

namespace CandidateSearch.Api.Dtos;

public sealed class RegisterRequest
{
    [Required]
    [EmailAddress]
    public string Email { get; set; } = string.Empty;

    [Required]
    [MinLength(8)]
    public string Password { get; set; } = string.Empty;

    public string? Name { get; set; }
    public short? Age { get; set; }
    public string? Gender { get; set; }
    public string? Location { get; set; }
    public string? Education { get; set; }
    public string? TenantSlug { get; set; }
}

public sealed class LoginRequest
{
    [Required]
    [EmailAddress]
    public string Email { get; set; } = string.Empty;

    [Required]
    public string Password { get; set; } = string.Empty;

    public string? TenantSlug { get; set; }
}

public sealed class LoginResponse
{
    public string Token { get; set; } = string.Empty;
    public int ExpiresIn { get; set; }
}
